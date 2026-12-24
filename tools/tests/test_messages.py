# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""訊息表的驗收。期望文字由人工依字典逐碼手推。"""
import os
import unittest
from pathlib import Path

import uuktext
from test_uuktext import fixture_dictionary

ORIG = Path(os.environ.get("UUKRUL_ORIG", "/orig"))


class Records(unittest.TestCase):
    def setUp(self):
        self.d = uuktext.Dictionary(fixture_dictionary())

    def test_title_length_and_context(self):
        # 表：兩筆指標，表尾是空筆 00。第一筆首碼 0D＝標題 3 bytes（含結尾 00）加情境 1；第二筆只有本文。
        data = b"\x05\x00\x0c\x00\x00" + b"\x0dA\x83\x00B\x84\x00" + b"\x01\x80\x00"
        self.assertEqual(
            uuktext.messages(data, self.d, table_size=4),
            ([(0, "title", "A ctx"), (0, "body", "Bend"), (1, "body", " foo")], []),
        )

    def test_null_pointers_are_not_reported(self):
        data = b"\x00\x00\x04\x00" + b"\x00"
        self.assertEqual(uuktext.messages(data, self.d, table_size=4), ([], []))

    def test_broken_records_are_reported(self):
        # 第一筆標題長度 4 沒有落在 00；第二筆首碼為 0，指標卻不是空指標。
        data = b"\x05\x00\x09\x00\x00" + b"\x11AB\x00" + b"\x00\x00"
        self.assertEqual(uuktext.messages(data, self.d, table_size=4), ([], [0, 1]))


    def test_title_length_without_terminator(self):
        # 首碼 0D＝標題記 3 bytes，情境 1，可是 3 bytes 都是字，00 在第 4 個。標題仍然完整，本文是空的，不列。
        data = b"\x03\x00\x00" + b"\x0dAB\x83\x00"
        self.assertEqual(uuktext.messages(data, self.d, table_size=2), ([(0, "title", "AB ctx")], []))


@unittest.skipUnless((ORIG / "MSG.TBL").is_file(), "沒有原版檔案")
class Tables(unittest.TestCase):
    def setUp(self):
        self.d = uuktext.Dictionary((ORIG / "DICTION.TBL").read_bytes())

    def read(self, name, size):
        try:
            return uuktext.messages((ORIG / name).read_bytes(), self.d, size)
        except uuktext.TextError as e:
            self.fail(e)

    def test_every_pointer_is_decoded_or_reported(self):
        # 空指標指到表內或表尾（0x200、0xA00）。未解的 8 筆見 docs/re/002。
        unresolved = {"MSG.TBL": [*range(1266, 1274)]}
        for name, size in (("MSG.TBL", 0xA00), ("CGMSG.TBL", 0x200), ("ENDMSG.TBL", 0x20)):
            with self.subTest(name):
                data = (ORIG / name).read_bytes()
                live = {i for i in range(size // 2) if data[2 * i] | data[2 * i + 1] << 8 > size}
                rows, bad = self.read(name, size) or ([], [])
                self.assertEqual(bad, unresolved.get(name, []))
                self.assertEqual({r[0] for r in rows} | set(bad), live)

    def test_known_messages(self):
        rows, _ = self.read("MSG.TBL", 0xA00) or ([], [])
        got = {(i, part): text for i, part, text in rows}
        self.assertEqual(got.get((21, "title")), " the market place")
        self.assertEqual(got.get((752, "title")), " one miserable copper coin")  # 第 0 關 (15,12) 的鐵箱，原版印出來的
        self.assertTrue(got.get((0, "body"), "").startswith(
            " the passage from your entrance into Eriosthe slopes downward steeply."))


if __name__ == "__main__":
    unittest.main()
