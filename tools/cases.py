# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""產生走訪用的劇本，給 uukrul-survey -cases。經 tools/probe.sh cases <種類> 執行。

有些訊息要特定的條件才出現。條件由原版的關卡檔與 MSGDIR.TBL 算出，位址與格式見 docs/re/005、007。
每行五欄：名稱、關卡:x:y:朝向、存檔位元組、進關後的位元組、按鍵。
"""
import struct
import sys
from pathlib import Path

LEVELS = ("INTRO SHOPS CAVES CIRCLE CROSS CAVRN1 CAVRN2 QUEER BITS KAURI URN "
          "PYRAMD HAMMR1 HAMMR2 LEGION CUBE PALAC1 PALAC2 PALAC3 CHAOS").split()
COLUMNS, ROWS, EVENTS_AT, EVENTS = 25, 16, 0x320, 112
STEP = ((0, 1), (1, 0), (0, -1), (-1, 0))  # 北、東、南、西
OPEN, TORCH, WALL, DOOR = range(4)         # 火把是牆上有火把，一樣不能走
LIVE_LEVEL, SEED = 0x3816, 0xB240          # 遊戲資料段：目前關卡、亂數種子
PARTY, MEMBER, ITEM_COUNT, ITEMS = 0x33A2, 0x60, 0x28, 0x2A
MONEY, CLOCK = 0x3328, 0x333B
ROOM = 7                                   # 事件類型：房間描述
ITEM_KINDS = 128


class Level:
    """一關的格子與事件記錄。"""

    def __init__(self, number, data):
        self.number, self.data = number, data

    def cell(self, x, y):
        return struct.unpack_from("<H", self.data, 2 * (ROWS * x + y))[0]

    def wall(self, x, y, facing):
        return self.cell(x, y) >> 2 * facing & 3

    def events(self):
        """逐一回傳 (x, y, 類型, 參數)。一格可以有好幾筆，位元 0 是 1 表示後面還有。"""
        for x in range(COLUMNS):
            for y in range(ROWS):
                n = 4 * x + (self.cell(x, y) >> 8 & 15)
                more = n > 4 * x
                while more and n < EVENTS:
                    record = struct.unpack_from("<H", self.data, EVENTS_AT + 2 * n)[0]
                    yield x, y, record >> 1 & 31, record >> 6
                    more, n = record & 1, n + 1

    def sides(self, x, y):
        """回傳 (起點 x, 起點 y, 朝向, 起點那面牆, 自己這面牆)。能不能走進來看起點那面。"""
        for facing, (dx, dy) in enumerate(STEP):
            px, py = x - dx, y - dy
            if 0 <= px < COLUMNS and 0 <= py < ROWS:
                yield px, py, facing, self.wall(px, py, facing), self.wall(x, y, (facing + 2) % 4)

    def opened(self, x, y, facing):
        """改記憶體：打開那面牆，並拿掉那一格自己的事件，免得還沒走就跳出來。"""
        value = self.cell(x, y) & ~(3 << 2 * facing) & ~0xF00
        at = LIVE_LEVEL + 2 * (ROWS * x + y)
        return poke({at: value & 255, at + 1: value >> 8})


def poke(values):
    return ",".join(f"{at:X}={v:X}" for at, v in values.items())


def seed(value):
    return poke({SEED: value & 255, SEED + 1: value >> 8 & 255})


def carry(kind):
    """第一位隊員只帶一件沒鑑定過的物品。"""
    return poke({PARTY + ITEM_COUNT: 1, PARTY + ITEM_COUNT + 1: 0, PARTY + ITEMS: kind, PARTY + ITEMS + 1: 0})


def rooms(levels, facings):
    """每則房間描述從指定的方向走進去，出來再進去一次：第一次印本文，之後印標題。先轉身，選單才會跟著牆更新。"""
    for lv in levels:
        for x, y, kind, value in lv.events():
            if kind != ROOM:
                continue
            index = value >> 1
            wanted = facings[index] | facings[index] >> 4
            for px, py, facing, _, _ in lv.sides(x, y):
                if wanted >> facing & 1:
                    yield (f"房間 {index} {lv.number}:{x}:{y}", f"{lv.number}:{px}:{py}:{(facing + 3) % 4}", "-",
                           lv.opened(px, py, facing), "d w d d w d d w")


def oneway(levels, _):
    """單向進入的事件格：自己這面是牆，隔壁那面是門或通道。"""
    for lv in levels:
        for x, y, kind, value in lv.events():
            for px, py, facing, theirs, own in lv.sides(x, y):
                if kind and theirs in (OPEN, DOOR) and own not in (OPEN, DOOR):
                    yield (f"單向 {lv.number}:{x}:{y} {kind}/{value}", f"{lv.number}:{px}:{py}:{(facing + 3) % 4}", "-",
                           "-", "d w Enter")


def again(levels, _):
    """走進去、離開、再走進去：第二次的描述不同。"""
    for lv in levels:
        seen = set()
        for x, y, kind, value in lv.events():
            ways = [w for w in lv.sides(x, y) if w[3] in (OPEN, DOOR)]
            if kind in (0, ROOM) or (kind, value) in seen or not ways:
                continue
            seen.add((kind, value))
            px, py, facing = ways[0][:3]
            yield (f"再進 {lv.number}:{x}:{y} {kind}/{value}", f"{lv.number}:{px}:{py}:{facing}", "-",
                   seed(16 * x + y), "w Enter d d w d d w Enter")


def sage(_, __):
    """賢者逐件鑑定。八件一份，錢先補滿。"""
    money = poke({MONEY: 0x99, MONEY + 1: 0x99, MONEY + 2: 0x99})
    for first in range(0, ITEM_KINDS, 8):
        keys = " ".join(f"@{carry(kind)},{money} 1 a y" for kind in range(first, first + 8))
        yield f"鑑定 {first}", "3:12:14:2", "-", "-", "w Enter " + keys


def use(_, __):
    """逐件使用，每種用法都試。"""
    for kind in range(ITEM_KINDS):
        yield f"使用 {kind}", "0:3:5:0", "-", carry(kind), "u 1 a *8"


def guild(_, __):
    """每個職業的二十位人選。人選由時鐘的兩個數字決定，空缺的隊員狀態是 9。"""
    for member in range(4):
        r = 0x80 + MEMBER * member
        vacant = poke({r + 0x0C: 9, r + 0x12: 0, r + 0x13: 0, r + 0x5A: 0, r + 0x5B: 2})
        for n in range(20):
            tens, ones = divmod(5 * n, 10)
            yield (f"公會 {member} {n}", "1:15:13:2", vacant, "-",
                   f"w @{poke({CLOCK: tens << 4 | ones})} {member + 1} 1 Enter Enter")


def listen(levels, _):
    """每關挑三扇門，反覆傾聽。"""
    for lv in levels:
        doors = [(x, y, f) for x in range(COLUMNS) for y in range(ROWS) for f in range(4)
                 if lv.wall(x, y, f) == DOOR and not lv.cell(x, y) >> 8 & 15]
        for x, y, f in doors[:3]:
            yield f"聽門 {lv.number}:{x}:{y}", f"{lv.number}:{x}:{y}:{f}", "-", seed(7 * lv.number + x), " ".join("l" * 14)


KINDS = {f.__name__: f for f in (rooms, oneway, again, sage, use, guild, listen)}


def main(kind):
    orig = Path("/orig")
    levels = [Level(n, (orig / f"MZ{name}.LEV").read_bytes()) for n, name in enumerate(LEVELS)]
    for row in KINDS[kind](levels, (orig / "MSGDIR.TBL").read_bytes()):
        print("\t".join(row))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in KINDS:
        sys.exit("種類：" + "、".join(KINDS))
    main(sys.argv[1])
