# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""抽取與譯文檢查的驗收。"""
import os
import unittest
from pathlib import Path

import extract
import uukcheck

ORIG = Path(os.environ.get("UUKRUL_ORIG", "/orig"))


SOURCE = {"code:A:1": "~Cast  ^ $", "code:A:2": "Door", "msg:A:3:body": "\x7f a\\x7f"}
HEAD = "key\tsource\ttranslation\tstatus\tnote\n"


def row(key, source, translation, status="draft"):
    return f"{key}\t{source}\t{translation}\t{status}\t\n"


class Check(unittest.TestCase):
    def errors(self, body):
        return [e.split("：")[0] for e in uukcheck.check(HEAD + body, SOURCE)]

    def test_accepts_matching_control_codes(self):
        self.assertEqual(self.errors(row("code:A:1", "~Cast  ^ $", "~C施法 ^ $") + row("code:A:2", "Door", "門")), [])

    def test_reports_each_defect(self):
        self.assertEqual(self.errors(row("code:A:1", "~Cast  ^ $", "施法 ^ $")), ["第 2 行 控制碼不符"])
        self.assertEqual(self.errors(row("code:A:9", "x", "甲")), ["第 2 行 孤兒 key"])
        self.assertEqual(self.errors(row("code:A:2", "door", "門")), ["第 2 行 原文不符"])
        self.assertEqual(self.errors(row("code:A:2", "Door ", "門")), ["第 2 行 原文不符"])
        self.assertEqual(self.errors(row("code:A:2", "Door", "門") * 2), ["第 3 行 key 重複"])
        self.assertEqual(self.errors("code:A:2\t門\n"), ["第 2 行 欄數不是 5"])
        self.assertEqual(self.errors(row("code:A:2", "Door", "門", "done")), ["第 2 行 status 不明"])

    def test_escapes_keep_literal_backslash(self):
        # 原文是控制字元 7F、空白、a、反斜線、x7f 四個普通字元。
        self.assertEqual(self.errors(row("msg:A:3:body", "\\x7f a\\\\x7f", "\\x7f 甲\\\\x7f")), [])


class SourceCatalog(unittest.TestCase):
    def test_round_trip(self):
        text = extract.catalog(SOURCE.items())
        self.assertEqual(text.split("\n")[0], "key\tsource")
        self.assertIn("msg:A:3:body\t\\x7f a\\\\x7f\n", text)
        self.assertEqual(uukcheck.read_source(text), SOURCE)


@unittest.skipUnless((ORIG / "UUKRUL.OVR").is_file(), "沒有原版檔案")
class Extraction(unittest.TestCase):
    def test_known_keys(self):
        rows, unresolved = extract.collect(ORIG)
        got = dict(rows)
        # 執行期 1869:1E55 印出的字串；單元起點 0x1D180 加 0x1E55。
        self.assertEqual(got.get("code:UUKRUL.OVR:1EFD5"), "Party details:")
        self.assertEqual(got.get("msg:MSG.TBL:21:title"), " the market place")
        self.assertEqual(got.get("code:UUKRUL.EXE:4B6C"), "~Play the game")
        self.assertEqual(len(got), len(rows), "key 重複")
        self.assertIn("msg:MSG.TBL:752", unresolved)


if __name__ == "__main__":
    unittest.main()
