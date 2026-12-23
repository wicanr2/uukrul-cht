# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""執行時才產生的字也要在字型裡（第二輪獨立審查 B-1）。"""
import unittest

import font

HEAD = "key\tsource\ttranslation\tstatus\tnote\n"


class Runtime(unittest.TestCase):
    def test_pronouns_and_symbols_are_always_included(self):
        # 規格 007 §3 的代名詞，以及規格 006 §3 的圖示。
        chars = font.characters([HEAD])
        for ch in "他她的↵£":
            self.assertIn(ch, chars)

    def test_arrows_quotes_and_colon_are_always_included(self):
        # 規格 009：箭頭提示、賢者說話的引號、選定物品後面的冒號，都由執行端加上。
        chars = font.characters([HEAD])
        for ch in "←→「」：":
            self.assertIn(ch, chars)


if __name__ == "__main__":
    unittest.main()
