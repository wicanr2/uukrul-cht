# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""牆上圖畫裡的字（docs/spec/023）。期望值由人工依格式手推，原版那一張由畫面抄下。"""
import os
import struct
import unittest
from pathlib import Path

import uukcheck
import uuktext

ORIG = Path(os.environ.get("UUKRUL_ORIG", "/orig"))


def line(text):
    return text[:-1].encode("latin1") + bytes([ord(text[-1]) | 0x80])


class Drawings(unittest.TestCase):
    def test_words_in_print_order(self):
        first = b"\x03" + line("D42A") + line("10old0hall") + line("0") + line("4aB0") + b"0gate\x80"
        second = b"\x01" + line("0a0") + b"D2A\x80"  # 沒有三個字母以上的字
        data = struct.pack("<3H", 6, 6 + len(first), 0) + first + second
        self.assertEqual(uuktext.drawings(data), {0: "old hall aaaa gate"})

    def test_last_line_may_end_without_the_end_mark(self):
        # 原版第 27 張沒有結尾記號，讀到下一張的起點為止。
        first = b"\x02" + line("0left")
        second = b"\x02" + line("0right") + b"0\x80"
        data = struct.pack("<3H", 6, 6 + len(first), 0) + first + second
        self.assertEqual(uuktext.drawings(data), {0: "left", 1: "right"})

    def test_caption_has_its_own_room(self):
        header = "\t".join(uukcheck.HEADER)
        row = "\n".join([header, "draw:INSCRIPS.TBL:1\tgate\t{}\tdraft\t"])
        serif = bytes(1024)
        self.assertEqual(uukcheck.overflow(row.format("門" * 27), serif, lambda c: ord(c) > 0x2E80), [])
        self.assertEqual(len(uukcheck.overflow(row.format("門" * 28), serif, lambda c: ord(c) > 0x2E80)), 1)


class OriginalDrawings(unittest.TestCase):
    def test_market_signpost(self):
        path = ORIG / "INSCRIPS.TBL"
        if not path.exists():
            self.skipTest("沒有原版檔案")
        got = uuktext.drawings(path.read_bytes())
        self.assertEqual(len(got), 22)
        self.assertEqual(got[19], "market area temples meeting hall storage")
        self.assertEqual(got[23], "a b c turbine layout")


if __name__ == "__main__":
    unittest.main()
