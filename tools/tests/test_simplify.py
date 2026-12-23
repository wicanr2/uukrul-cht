# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""簡體譯文的產生（docs/spec/011）。"""
import unittest
from pathlib import Path

import simplify

TERMS, OPENCC = Path("/text/zh-CN.tsv"), Path("/opencc")  # 由 tools/tdd.sh 掛入
OWN = "traditional\tsimplified\tnote\n著名\t著名\t\n著\t着\t\n儲存\t保存\t\n「\t“\t\n"
CHARS = "瞭\t瞭 了\n後\t后\n門\t门\n儲\t储\n"
PHRASES = "瞭解\t了解\n"


class Convert(unittest.TestCase):
    def setUp(self):
        self.tables = [simplify.table(OWN, skip_header=True), simplify.table(PHRASES), simplify.table(CHARS)]

    def test_longest_match_and_order(self):
        for zh, want in (("看著後門", "看着后门"), ("著名", "著名"), ("瞭解", "了解"), ("瞭", "瞭"), ("儲存", "保存"), ("儲水", "储水"),
                         ("「~C^ %3", "“~C^ %3"), ("", "")):
            self.assertEqual(simplify.convert(zh, self.tables), want)

    def test_only_translation_column_changes(self):
        tsv = "key\tsource\ttranslation\tstatus\tnote\ncode:A:1\tDoor 門\t後門\\x7f\tdraft\t看著\nb\ts\t\tblank\t\n"
        self.assertEqual(simplify.simplify(tsv, self.tables), tsv.replace("\t後門\\x7f\t", "\t后门\\x7f\t"))

    # 標籤要轉簡體；可以用中文打的詞已經繁簡都收，照樣複製。
    def test_side_files(self):
        labels = "english\ttranslation\tnote\nBack\t後門\t看著\n"
        self.assertEqual(simplify.side_files({"labels.tsv": labels, "input.tsv": "後門\tdoor\t\n"}, self.tables),
                         {"labels.tsv": "english\ttranslation\tnote\nBack\t后门\t看著\n", "input.tsv": "後門\tdoor\t\n"})


@unittest.skipUnless(TERMS.is_file() and OPENCC.is_dir(), "沒有字表")
class RealTables(unittest.TestCase):
    def test_project_wording(self):
        tables = simplify.load(TERMS, OPENCC)
        for zh, want in (("你們看著後面", "你们看着后面"), ("空氣乾燥", "空气干燥"), ("儲存遊戲", "保存游戏"), ("瞭解", "了解"),
                         ("頭髮", "头发"), ("工具程式", "工具程序"), ("「走。」", "“走。”"), ("衝向", "冲向"), ("裡面", "里面")):
            self.assertEqual(simplify.convert(zh, tables), want)


if __name__ == "__main__":
    unittest.main()
