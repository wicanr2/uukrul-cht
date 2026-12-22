# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""uuktext 的驗收。期望文字由人工依雙字母表與字典逐碼手推，不取自程式輸出。"""
import os
import unittest
from pathlib import Path

import uuktext

ORIG = Path(os.environ.get("UUKRUL_ORIG", "/orig"))


def fixture_dictionary():
    """自製小字典：版面與 DICTION.TBL 相同，內容不是原版。"""
    data = bytearray(b"\xff" * 1536)
    common = [b" foo", b" bar", b"baz"]
    raw = b"".join(bytes([w[0] | 0x80]) + w[1:] for w in common)
    data[: len(raw)] = raw
    pairs = b"".join(bytes([0x41 + i, 0x61 + i % 26]) for i in range(31))
    data[0x182 : 0x182 + 62] = pairs
    ctx = b"\xa0ctx" + b"\xe5nd"
    data[0x200 : 0x200 + len(ctx)] = ctx
    return bytes(data)


class Expand(unittest.TestCase):
    def setUp(self):
        self.d = uuktext.Dictionary(fixture_dictionary())

    def test_pairs_words_and_literals(self):
        self.assertEqual(self.d.expand(b"x\x01\x02\x80\x82!", 0x200), "xAaBb foobaz!")

    def test_context_words_follow_common_words(self):
        self.assertEqual(self.d.expand(b"\x83\x84", 0x200), " ctxend")

    def test_unknown_code_is_an_error(self):
        with self.assertRaises(uuktext.TextError):
            self.d.expand(b"\xfe", 0x200)


class PascalStrings(unittest.TestCase):
    def test_requires_reference_and_reports_offset(self):
        code = b"\x90\x05Hello\x55\x8b\xec\xbf\x01\x00\x0e\x57" + b"\x04Lost\x55"
        found = uuktext.pascal_strings(code, base=0)
        self.assertEqual(found, [(1, "Hello")])


@unittest.skipUnless((ORIG / "DICTION.TBL").is_file(), "沒有原版檔案")
class Original(unittest.TestCase):
    def setUp(self):
        self.d = uuktext.Dictionary((ORIG / "DICTION.TBL").read_bytes())

    def test_first_exploration_message(self):
        # MSG.TBL 0x1795 起。手推：81= the, b9= passage, ae= from, ad= your, 1b=nt, 0b=an。
        raw = bytes.fromhex("81b9aead20651b720b6365")
        self.assertEqual(self.d.expand(raw, 0x200), " the passage from your entrance")

    def test_common_region_boundaries(self):
        self.assertEqual(self.d.expand(b"\x80\xa5\xca", 0x200), " you this magic")
        self.assertEqual(self.d.expand(b"\xcd\xdd", uuktext.CONTEXT_SHOP), " weapon fight")


if __name__ == "__main__":
    unittest.main()
