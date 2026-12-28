# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""字型子集工具的驗收。字模由人工寫出，不取自 Unifont。"""
import struct
import unittest

import font

HEAD = "key\tsource\ttranslation\tstatus\tnote\n"
# 半形 A：每列 0x81。全形「門」：每列左半 0xF0、右半 0x0F。
HEX = "0041:" + "81" * 16 + "\n9580:" + "F00F" * 16 + "\n"


class Subset(unittest.TestCase):
    def test_characters_come_from_translations_and_ascii(self):
        text = HEAD + "a\tDoor\t門\\x7f\tdraft\t開\nb\tx\t\tskip\t\n"
        chars = font.characters([text])
        self.assertIn("門", chars)
        self.assertIn("~", chars)
        self.assertNotIn("開", chars, "備註欄不算")
        self.assertNotIn("\x7f", chars, "控制碼沒有字模")

    def test_wide_glyph_is_split_into_halves(self):
        data = font.build(HEX, "A門")
        self.assertEqual(data[:16], b"GOLEMFNT" + struct.pack("<HHI", 8, 16, 3))
        glyphs = {}
        for i in range(3):
            row = data[16 + i * 21 : 16 + (i + 1) * 21]
            glyphs[struct.unpack("<I", row[:4])[0]] = row[5:]
        self.assertEqual(glyphs.get(0x41), b"\x81" * 16)
        self.assertEqual(glyphs.get(0x9580), b"\xf0" * 16)
        self.assertEqual(glyphs.get(0x9580 + 0x100000), b"\x0f" * 16)

    def test_every_han_character_is_included(self):
        # 玩家可以用輸入法取中文名（docs/spec/012），所以有字模的漢字全部收錄。
        self.assertEqual(font.letters(HEX), "門")

    def test_missing_glyph_is_an_error(self):
        with self.assertRaisesRegex(font.FontError, "缺"):
            font.build(HEX, "A缺")


if __name__ == "__main__":
    unittest.main()
