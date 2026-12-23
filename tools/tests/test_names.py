# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""名稱表、切片與組合句的抽取。原版部分的期望值取自執行期畫面與手推。"""
import os
import struct
import unittest
from pathlib import Path

import extract
import uuktext

ORIG = Path(os.environ.get("UUKRUL_ORIG", "/orig"))


def mark(text):
    raw = text.encode("latin1")
    return bytes([raw[0] | 0x80]) + raw[1:]


class Names(unittest.TestCase):
    def test_item_triplet(self):
        # 自製表：第 0 件三段各自獨立，第 1 件未鑑定名與鑑定後名相同。
        parts = ["rod", "long \x7f", "\x01\x7f\x09made \x04wood", "orb", "\x05\x06odd, b\x05heavy"]
        body, at = b"", []
        for p in parts:
            at.append(0xB000 + len(body))
            body += mark(p)
        pointers = [0xB000] * 384
        pointers[0], pointers[128], pointers[256] = at[0], at[1], at[2]
        pointers[1], pointers[129], pointers[257] = at[3], at[3], at[4]
        items = uuktext.items(struct.pack("<384H", *pointers) + body)
        self.assertEqual(items[0], ("rod", "long rod", "the rod are made of wood"))
        self.assertEqual(items[1], ("orb", "orb", "it is odd, bit heavy"))

    def test_monsters_skip_blanks(self):
        table = bytes(0x550) + mark("Dog") + mark("Cave Bat") + b"\x80" + mark("$") + mark("Rat") + b"\xff\xff"
        self.assertEqual(uuktext.monsters(table), {0: "Dog", 1: "Cave Bat", 4: "Rat"})


@unittest.skipUnless((ORIG / "ITEMNAME.TBL").is_file(), "沒有原版檔案")
class Original(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = dict(extract.collect(ORIG)[0])

    def test_items_seen_on_screen(self):
        have = {v for k, v in self.rows.items() if k.startswith("item:")}
        for text in ("gown and cloak", "everyday pieces of clothing", "standard robes", "the robes are made of heavy fabric",
                     "leather coif", "it has a red tinge to it", "short sword", "coil of rope"):
            self.assertIn(text, have)
        self.assertEqual(self.rows["item:1:base"], "robes")
        self.assertEqual(self.rows["item:1:name"], "standard robes")
        self.assertNotIn("item:0:name", self.rows, "同名不重複列")

    def test_monster_names(self):
        have = [v for k, v in self.rows.items() if k.startswith("monster:")]
        self.assertIn("Uukrul", have)
        self.assertNotIn("$", have)
        self.assertTrue(all(v.isprintable() for v in have))

    def test_slices(self):
        have = {v for k, v in self.rows.items() if k.startswith("slice:")}
        for text in ("Fighter (", "Priest (", "Magician (", "Guard)    ", "Bishop)   ", "Enchanter)", "      Fire", "   Healing", " Knowledge"):
            self.assertIn(text, have)

    def test_joins(self):
        self.assertEqual(self.rows["join:sanctuary"], "Sanctuary *:")
        self.assertEqual(self.rows["join:select-armor"], "Select *,  ~Z none,  ~$ no change")

    def test_join_parts_must_exist(self):
        with self.assertRaises(uuktext.TextError):
            extract.joins({"code:A:1": "Sanctuary "}, {"join:x": ("Sanctuary ", "*", "?")})


if __name__ == "__main__":
    unittest.main()
