# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""從原版檔案抽出英文，寫到 text/en.tsv。經 tools/run.sh 執行。

key：code:<檔名>:<長度位元組的檔案位移>、msg:<檔名>:<索引>:<title|body>，
以及 item:、monster:、slice:、join:（docs/spec/008）、draw:（docs/spec/023）。
"""
import struct
import sys
from pathlib import Path

import uuktext

TABLES = (("MSG.TBL", 0xA00), ("CGMSG.TBL", 0x200), ("ENDMSG.TBL", 0x20))


def mz_segments(data):
    """回傳 MZ 檔各程式段的檔案起點，取自重定位項指到的段值。"""
    last, pages, relocs, header = struct.unpack_from("<4H", data, 2)
    table = struct.unpack_from("<H", data, 24)[0]
    base = header * 16
    end = pages * 512 - (512 - last if last else 0)
    segments = {0}
    for i in range(relocs):
        off, seg = struct.unpack_from("<2H", data, table + 4 * i)
        pos = base + seg * 16 + off
        if pos + 2 <= end:
            segments.add(struct.unpack_from("<H", data, pos)[0])
    return sorted({base + s * 16 for s in segments if base + s * 16 < end}), end


def ovr_units(data):
    """UUKRUL.OVR 檔頭從位移 4 起是 u32 單元起點，遇 0 結束。0x100 起的區段一併掃描。"""
    starts, pos = [0x100], 4
    while (value := struct.unpack_from("<I", data, pos)[0]) != 0:
        starts.append(value)
        pos += 4
    return starts, len(data)


# UUKRUL.LIB 各程式段的檔案起點。段與段緊密相接，MZ 重定位表是空的，只能由執行期記憶體比對
# （docs/re/005）。最後一段是執行期程式庫，沒有玩家可見的文字。
_LIB = (0x274, 0xB9F, 0x2A58, 0x2F8F, 0x38FE, 0x42DE, 0x4CFE, 0x4D3E, 0x6387, 0x6477, 0x7DE2, 0x8632, 0x898B, 0x8A3B, 0x8A8B, 0x9618, 0x96B8)


def lib_segments(data):
    return list(_LIB), len(data)


def collect(orig):
    rows, unresolved = {}, []
    for name, split in (("UUKRUL.EXE", mz_segments), ("UUKRUL.LIB", lib_segments), ("UUKRUL.OVR", ovr_units)):
        data = (orig / name).read_bytes()
        starts, end = split(data)
        for a, b in zip(starts, starts[1:] + [end]):
            for off, text in uuktext.pascal_strings(data[a:b], a):
                rows[f"code:{name}:{off:X}"] = text
    dictionary = uuktext.Dictionary((orig / "DICTION.TBL").read_bytes())
    for name, size in TABLES:
        found, bad = uuktext.messages((orig / name).read_bytes(), dictionary, size)
        rows.update({f"msg:{name}:{i}:{part}": text for i, part, text in found})
        unresolved += [f"msg:{name}:{i}" for i in bad]
    for i, (base, name, desc) in uuktext.items((orig / "ITEMNAME.TBL").read_bytes()).items():
        rows[f"item:{i}:base"] = base
        if name != base:
            rows[f"item:{i}:name"] = name
        rows[f"item:{i}:desc"] = desc
    rows.update({f"monster:{i}": n for i, n in uuktext.monsters((orig / "MONSTERS.TBL").read_bytes()).items()})
    rows.update({f"draw:INSCRIPS.TBL:{i}": words for i, words in uuktext.drawings((orig / "INSCRIPS.TBL").read_bytes()).items()})
    code = {k: v for k, v in rows.items() if k.startswith("code:")}
    rows.update(slices(code))
    rows.update(joins(code, JOINS))
    return list(rows.items()), unresolved


# 打包成一條的字串：各切片的（起點, 長度）
_TITLES = [(i * 10, 10) for i in range(6)]
_CLASSES = [(0, 9), (10, 9), (20, 8), (30, 10)]
_GODS = [(i * 7, 7) for i in range(4)]
_ARKANA = [(i * 10, 10) for i in range(5)]
# 戰鬥動詞：每格 7 個字元，前 6 個是動詞（補空白），最後 1 個是音效碼（規格 010）
_VERBS = {
    "attackHstrikeyscald Hswoop b": (6, 6, 5, 5), "hit   zswing vburn  Hdart  b": (3, 5, 4, 4), "bite  hclaw  frip   gthrustv": (4, 4, 3, 6),
    "stab  ~slashewcut   ztoucheH": (4, 6, 3, 6), "lunge rgraze Hsnap  bsting H": (5, 5, 4, 5),
}
_METALS = [(4, 4), (10, 6), (18, 6), (28, 4), (32, 8), (41, 7)]
_WORDS = {  # 固定寬度的詞表，去掉補空白
    "two  threefour five ": [(0, 3), (5, 5), (10, 4), (15, 4)],
    "a    two  threefour five six  seveneight": [(0, 1), (5, 3), (10, 5), (15, 4), (20, 4), (25, 3), (30, 5), (35, 5)],
    "one  two  threefour five ": [(0, 3), (5, 3), (10, 5), (15, 4), (20, 4)],
    "`crimson`maroon n`ochre `violet ": [(0, 8), (8, 7), (16, 7), (24, 7)],
    "fits snugly  slips easily fits securely": [(0, 11), (13, 12), (26, 13)],
    "NorthEast SouthWest ": [(0, 5), (5, 4), (10, 5), (15, 4)],
    "I  II IIIIV V  VI ": [(0, 1), (3, 2), (6, 3), (9, 2), (12, 1), (15, 2)],
    "`evidence of    `the outline of `the presence of ": [(0, 12), (16, 15), (32, 16)],
    "glows moves throbs": [(0, 5), (6, 5), (12, 6)],
    "detect the shapediscern the form": [(0, 16), (16, 16)],
    "rockcragringhook": [(0, 4), (4, 4), (8, 4), (12, 4)],
    "there is a   you can see a": [(0, 10), (13, 13)],
    "below        down there   at the bottom": [(0, 5), (13, 10), (26, 13)],
    "above     up there  at the top": [(0, 5), (10, 8), (20, 10)],
}
SLICES = {
    **_WORDS,
    "code:UUKRUL.OVR:195D2": [(0, 11), (11, 7)],
    "code:UUKRUL.OVR:15A5C": _METALS,
    "code:UUKRUL.OVR:15CC4": [(6, 4), (15, 5), (20, 10), (33, 7), (41, 9)],
    "code:UUKRUL.OVR:16094": [(0, 5), (7, 6), (14, 7), (21, 7)],
    **{text: [(i * 7, n) for i, n in enumerate(sizes)] for text, sizes in _VERBS.items()},
    "code:UUKRUL.EXE:2F1C": _TITLES, "code:UUKRUL.EXE:2F59": _TITLES, "code:UUKRUL.OVR:1E4F6": _TITLES, "code:UUKRUL.OVR:1E533": _TITLES,
    "Fighter ( Paladin ( Priest (  Magician (": _CLASSES,
    "  Ufthu DruthoGolthurFshofth": _GODS,
    "      Fire     FrostProtection   Healing Knowledge": _ARKANA,
}

# 執行時組合的句子。* 是可變的部分，其餘都要是程式字串。
JOINS = {
    "join:sanctuary": ("Sanctuary ", "*", ":"),
    "join:select-armor": ("Select ", "*", ",  ~Z none,  ~$ no change"),
    "join:used-up": ("*", " ", "(used`up)"),
    "join:broken": ("*", " ", "(broken)"),
    "join:now-has": ("^ now has the ", "*"),
    "join:shrine": ("Shrine of ", "*", ":"),
    "join:no-suitable": ("No suitable ", "*"),
    "join:successor": ("*", " takes up the possessions passed on from^,", " dons] Soul Amulet, and joins your party"),
    "join:takes-the": ("^ takes the ", "*"),
    "join:ground-a": ("there is a ", "*", " on the ground here"),
    "join:ground-an": ("there is an ", "*", " on the ground here"),
    "join:ground-some": ("there is some ", "*", " on the ground here"),
    "join:ground-are": ("there are some ", "*", " on the ground here"),
}


def slices(code):
    """SLICES 的鍵可以是 key，也可以是內容（同一條字串在兩個程式各有一份）。"""
    out = {}
    for key, text in code.items():
        for start, size in SLICES.get(key) or SLICES.get(text) or ():
            out[f"slice:{key.removeprefix('code:')}:{start}"] = text[start : start + size]
    return out


def joins(code, table):
    known = set(code.values())
    for key, parts in table.items():
        for part in parts:
            if part != "*" and part not in known:
                raise uuktext.TextError(f"{key} 的 {part!r} 不在程式字串裡")
    return {key: "".join(parts) for key, parts in table.items()}


def catalog(rows):
    return "key\tsource\n" + "".join(f"{key}\t{uuktext.escape(text)}\n" for key, text in rows)


def main():
    rows, unresolved = collect(Path("/orig"))
    Path("/text/en.tsv").write_text(catalog(rows), encoding="utf-8", newline="\n")
    for prefix in ("code:UUKRUL.EXE", "code:UUKRUL.LIB", "code:UUKRUL.OVR", *(f"msg:{n}" for n, _ in TABLES), "item:", "monster:", "slice:", "join:", "draw:"):
        chosen = [t for k, t in rows if k.startswith(prefix)]
        print(f"{prefix}\t{len(chosen)} 條\t{sum(map(len, chosen))} 字元")
    print("未解：" + "、".join(unresolved), file=sys.stderr)


if __name__ == "__main__":
    main()
