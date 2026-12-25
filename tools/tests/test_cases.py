# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""劇本產生器的驗收。關卡由測試自己拼，不用原版檔案。"""
import struct
import unittest

import cases


def level(cells, records):
    """cells：{(x, y): (北, 東, 南, 西, 事件)}，沒列的四面是牆。records：{記錄編號: 值}。"""
    data = bytearray(1024)
    for x in range(cases.COLUMNS):
        for y in range(cases.ROWS):
            n, e, s, w, event = cells.get((x, y), (2, 2, 2, 2, 0))
            struct.pack_into("<H", data, 2 * (16 * x + y), n | e << 2 | s << 4 | w << 6 | event << 8)
    for index, value in records.items():
        struct.pack_into("<H", data, 0x320 + 2 * index, value)
    return cases.Level(3, bytes(data))


class Cases(unittest.TestCase):
    def test_room_is_entered_from_the_facing_that_prints_it(self):
        # (5,5) 的第 1 個事件是第 21 號記錄；類型 7、參數 80 是第 40 則描述，只有朝東才印。
        lv = level({(5, 5): (2, 2, 2, 2, 1)}, {21: 80 << 6 | 7 << 1})
        facings = bytearray(512)
        facings[40] = 1 << 1
        got = list(cases.rooms([lv], facings))
        self.assertEqual([(r[0], r[1]) for r in got], [("房間 40 3:5:5", "3:4:5:0")])
        # (4,5) 在 3816h + 32*4 + 2*5 = 38A0h；四面是牆 AAh，打開東面剩 A2h。
        self.assertEqual(got[0][3], "38A0=A2,38A1=0")

    def test_oneway_needs_a_passage_on_the_other_side(self):
        cells = {(5, 5): (3, 2, 2, 2, 1),  # 自己：北邊是門，其他是牆
                 (4, 5): (2, 3, 2, 2, 0),  # 西鄰朝東是門：單向
                 (6, 5): (2, 2, 2, 1, 0),  # 東鄰朝西是有火把的牆：走不過來
                 (5, 6): (2, 2, 3, 2, 0)}  # 北鄰朝南是門：兩面都通，不算單向
        got = list(cases.oneway([level(cells, {21: 9 << 1})], None))
        self.assertEqual([r[1] for r in got], ["3:4:5:0"])

    def test_a_cell_can_hold_several_events(self):
        # 第 21 號記錄的位元 0 是 1，所以同一格還有第 22 號；第 22 號之後就停。
        lv = level({(5, 5): (2, 2, 2, 2, 1)}, {21: 9 << 6 | 1, 22: 5 << 6 | 11 << 1, 23: 8 << 1})
        self.assertEqual(list(lv.events()), [(5, 5, 0, 9), (5, 5, 11, 5)])

    def test_every_guild_candidate_once(self):
        rows = list(cases.guild(None, None))
        self.assertEqual(len({(r[2], r[4]) for r in rows}), 80)
        self.assertIn("@333B=95 4 1", rows[-1][4])


if __name__ == "__main__":
    unittest.main()
