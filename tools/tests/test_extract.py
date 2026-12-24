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

    def test_conflicting_translations(self):
        # 執行時只用英文原文查，同一句有兩種譯文就無法開機。物品名與組合句各自成一類。
        a = HEAD + row("code:A:1", "Door", "門") + row("item:1:base", "Door", "大門") + row("code:A:3", "Key", "", "skip")
        b = HEAD + row("code:A:2", "Door", "大門") + row("code:A:4", "Key", "鑰匙")
        self.assertEqual(uukcheck.conflicts({"a": a}), [])
        self.assertEqual(uukcheck.conflicts({"a": a, "b": b}), ["b 第 2 行 與 a 的譯文不同：Door"])

    def test_part_rows(self):
        # 片段可以沒有譯文，但隊員名的符號不能少；同一句可以另有整句的譯文。
        source = {"code:A:1": "the ", "code:A:2": " at^", "code:A:3": "the "}
        errors = lambda body: [e.split("：")[0] for e in uukcheck.check(HEAD + body, source)]
        self.assertEqual(errors(row("code:A:1", "the ", "", "part") + row("code:A:2", " at^", "向^", "part")), [])
        self.assertEqual(errors(row("code:A:2", " at^", "", "part")), ["第 2 行 控制碼不符"])
        both = HEAD + row("code:A:1", "the ", "", "part") + row("code:A:3", "the ", "那個")
        self.assertEqual(uukcheck.conflicts({"a": both}), [])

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
        self.assertIn("msg:MSG.TBL:1266", unresolved)

    def test_library_strings(self):
        # 執行期在撿拾物品、傳送站、遊戲選單看到的句子。期望值是直接在檔案裡找到的位置。
        data = (ORIG / "UUKRUL.LIB").read_bytes()
        got = dict(extract.collect(ORIG)[0])
        for text in ("Something lies here:", "(~1-~4) to pick it up", " on the ground here", "A teleport station:", "Press any key to continue."):
            at = data.index(bytes([len(text)]) + text.encode())
            self.assertEqual(got.get(f"code:UUKRUL.LIB:{at:X}"), text)
        self.assertNotIn("X&XFXf", got.values(), "這是機器碼，不是文字")

    def test_strings_with_member_symbol(self):
        # 走訪各關時看到的英文。7F 代表隊員的名字，也會出現在程式裡的字串。
        data, text = (ORIG / "UUKRUL.LIB").read_bytes(), "\x7f takes the money"
        at = data.index(bytes([len(text)]) + text.encode())
        self.assertEqual(dict(extract.collect(ORIG)[0]).get(f"code:UUKRUL.LIB:{at:X}"), text)

    def test_secret_door_verbs(self):
        # 發現暗門的句子開頭，兩個動詞各佔 11 格。
        got = dict(extract.collect(ORIG)[0])
        for start, text in ((0, "\x7f discovers"), (11, "\x7f finds")):
            self.assertEqual(got.get(f"slice:UUKRUL.OVR:195D2:{start}"), text)

    def test_combat_verbs(self):
        got = dict(extract.collect(ORIG)[0])
        for key, verb in (("6A5E:0", "attack"), ("6A5E:14", "scald"), ("6A98:14", "rip"), ("6AD2:21", "sting")):
            self.assertEqual(got.get("slice:UUKRUL.OVR:" + key), verb, "去掉補空白與音效碼")


if __name__ == "__main__":
    unittest.main()
