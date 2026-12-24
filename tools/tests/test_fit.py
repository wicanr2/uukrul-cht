# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""blank 狀態與寬度檢查的驗收。期望寬度是執行期量到的游標差，不取自字寬規則。"""
import os
import unittest
from pathlib import Path

import uukcheck

ORIG = Path(os.environ.get("UUKRUL_ORIG", "/orig"))
HEAD = "key\tsource\ttranslation\tstatus\tnote\n"
SOURCE = {"a": "s", "b": "~Map", "c": "Food: "}


class Blank(unittest.TestCase):
    def errors(self, body):
        return [e.split("：")[0] for e in uukcheck.check(HEAD + body, SOURCE)]

    def test_blank_has_no_translation(self):
        self.assertEqual(self.errors("a\ts\t\tblank\t\n"), [])
        self.assertEqual(self.errors("a\ts\t份\tblank\t\n"), ["第 2 行 blank 不應有譯文"])

    def test_blank_must_not_drop_control_codes(self):
        self.assertEqual(self.errors("b\t~Map\t\tblank\t\n"), ["第 2 行 控制碼不符"])


@unittest.skipUnless((ORIG / "SERIF.FNT").is_file(), "沒有原版檔案")
class Fit(unittest.TestCase):
    def setUp(self):
        self.serif = (ORIG / "SERIF.FNT").read_bytes()

    def test_width_matches_runtime(self):
        for text, width in {"Party details:": 70, "~Cast  ~Invoke  ~Use": 89, "Money: %": 43, "Food: ": 31, " unit": 24,
                            "s": 5, "(~1-~4) for profiles": 85, "~Generate a party": 85, "Gandalf": 39,
                            "~Label square,  ~Jump to label,  ~Home.  ~$ to exit.": 238}.items():
            self.assertEqual(uukcheck.text_width(self.serif, text), width, text)

    def test_overflow_counts_cells(self):
        # Food: 寬 31 點，可放 7 格。全形字兩格，~ 不佔格，% 與 $ 各佔一格。
        wide = lambda ch: ch > "\u2fff"
        rows = lambda zh: HEAD + f"c\tFood: \t{zh}\tdraft\t\n"
        self.assertEqual(uukcheck.overflow(rows("~食物：%"), self.serif, wide), [])
        self.assertEqual([e.split("：")[0] for e in uukcheck.overflow(rows("食物糧草"), self.serif, wide)], ["第 2 行 放不下"])
        self.assertEqual(uukcheck.overflow(HEAD + "a\ts\t\tblank\t\n", self.serif, wide), [])

    def test_names_in_lists(self):
        # 清單裡的物品名與怪物名照英文寬度排，放不下會整個留英文。mace 寬 23 點，可放 5 格。首字大寫時也要放得下。
        wide = lambda ch: ch > "\u2fff"
        errors = lambda key, en, zh: [e.split("：")[0] for e in uukcheck.overflow(HEAD + f"{key}\t{en}\t{zh}\tdraft\t\n", self.serif, wide)]
        self.assertEqual(errors("item:46:base", "mace", "釘頭錘"), ["第 2 行 放不下"])
        self.assertEqual(errors("item:46:name", "mace", "釘頭錘"), ["第 2 行 放不下"])
        self.assertEqual(errors("item:46:base", "mace", "釘錘"), [])
        self.assertEqual(errors("monster:5", "Bat", "大蝙蝠"), ["第 2 行 放不下"])
        self.assertEqual(errors("item:46:desc", "it is", "描述印在整行，不受英文寬度限制"), [])


if __name__ == "__main__":
    unittest.main()
