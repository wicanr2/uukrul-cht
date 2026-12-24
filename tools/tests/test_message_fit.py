# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""訊息譯文的檢查：代名詞可省略、行數不超過英文（docs/spec/007）。"""
import os
import unittest
from pathlib import Path

import uukcheck

ORIG = Path(os.environ.get("UUKRUL_ORIG", "/orig"))
HEAD = "key\tsource\ttranslation\tstatus\tnote\n"
SOURCE = {"msg:M:1:body": "^ drops] sword", "code:A:1": "[ is", "item:1:base": "pill"}


class Pronouns(unittest.TestCase):
    def errors(self, body):
        return [e.split("：")[0] for e in uukcheck.check(HEAD + body, SOURCE)]

    def test_pronouns_may_be_dropped(self):
        self.assertEqual(self.errors("msg:M:1:body\t^ drops] sword\t^丟下劍\tdraft\t\n"), [])
        self.assertEqual(self.errors("msg:M:1:body\t^ drops] sword\t^丟下]]劍\tdraft\t\n"), ["第 2 行 控制碼不符"])

    def test_names_must_stay(self):
        self.assertEqual(self.errors("msg:M:1:body\t^ drops] sword\t丟下]劍\tdraft\t\n"), ["第 2 行 控制碼不符"])


class Wrap(unittest.TestCase):
    def test_chinese_wrap_matches_runtime_rules(self):
        # 與 apps/uukrul/message_test.go 的 TestWrapZh 同一組案例。
        for text, cells, want in (("甲乙丙丁", 7, 2), ("甲乙丙。丁", 6, 2), ("甲乙「丙」", 6, 2), ("甲乙 Gandalf 丙", 9, 3), ("甲/乙丙", 6, 2)):
            self.assertEqual(len(uukcheck.wrap_zh(text, cells)), want, text)


@unittest.skipUnless((ORIG / "SERIF.FNT").is_file(), "沒有原版檔案")
class Lines(unittest.TestCase):
    def setUp(self):
        self.serif = (ORIG / "SERIF.FNT").read_bytes()

    def test_english_lines_match_runtime(self):
        # 執行期寬 125，印成兩行（trace 紀錄）。
        self.assertEqual(uukcheck.english_lines(self.serif, "Frodo hasn't got any special items to use.", 125), 2)
        self.assertEqual(uukcheck.english_lines(self.serif, "It is made of heavy wood.", 304), 1)
        self.assertEqual(uukcheck.english_lines(self.serif, "one/two", 304), 2)

    def test_message_overflow(self):
        wide = lambda ch: ch > "\u2fff"
        row = lambda key, en, zh: HEAD + f"{key}\t{en}\t{zh}\tdraft\t\n"
        self.assertEqual(uukcheck.overflow(row("msg:M:1:body", " you open the door", "你們打開門。"), self.serif, wide), [])
        long = uukcheck.overflow(row("msg:M:1:body", " you open the door", "你們" * 30), self.serif, wide)
        self.assertEqual([e.split("：")[0] for e in long], ["第 2 行 行數太多"])
        # 組合句會嵌進別的句子，不以原文寬度為準。清單裡的物品名見 test_fit。
        self.assertEqual(uukcheck.overflow(row("join:x", "* pill", "*藥丸丸丸丸"), self.serif, wide), [])


if __name__ == "__main__":
    unittest.main()
