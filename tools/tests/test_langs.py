# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""日文與韓文的檢查與合併（docs/spec/024）。期望值由韓文的尾音規則與欄寬手推。"""
import unittest

import font
import langs
import uukcheck

HEAD = "key\tsource\ttranslation\tstatus\tnote\n"


class Josa(unittest.TestCase):
    def test_hangul(self):
        for text, want in (("박쥐이(가) 온다", "박쥐가 온다"), ("용이(가) 온다", "용이 온다"), ("문을(를) 연다", "문을 연다"),
                           ("검으로(로)", "검으로"), ("칼으로(로)", "칼로"), ("활과(와) 창", "활과 창"), ("사제이(다).", "사제다.")):
            self.assertEqual(langs.josa(text), want)

    def test_digits_latin_brackets(self):
        for text, want in (("3은(는)", "3은"), ("2은(는)", "2는"), ("1으로(로)", "1로"), ("10을(를)", "10을"), ("Frodo은(는)", "Frodo는"),
                           ("Sam이(가)", "Sam이"), ("Gandalf을(를)", "Gandalf를"), ("Merrill으로(로)", "Merrill로"), ("Jack이(가)", "Jack이"),
                           ("Kate이(가)", "Kate가"), ("‘문’을(를)", "‘문’을"), ("(~1-~4)", "(~1-~4)")):
            self.assertEqual(langs.josa(text), want)


class Wrap(unittest.TestCase):
    def test_korean_breaks_at_spaces(self):
        self.assertEqual(langs.wrap("문을 열었다", 8, "ko"), ["문을", "열었다"])
        self.assertEqual(langs.wrap("하나둘셋넷 끝", 6, "ko"), ["하나둘", "셋넷", "끝"])

    def test_japanese_kinsoku(self):
        self.assertEqual(langs.wrap("あいうっと", 6, "ja"), ["あい", "うっと"])
        self.assertEqual(langs.wrap("ドアー", 4, "ja"), ["ド", "アー"])


class Script(unittest.TestCase):
    def test_wrong_letters(self):
        self.assertEqual(langs.script_errors("문을 연다. Tapu", "ko"), [])
        self.assertEqual(langs.script_errors("門을 연다", "ko"), ["有漢字或假名：門"])
        self.assertEqual(langs.script_errors("扉を開けた。", "ja"), [])
        self.assertEqual(langs.script_errors("门を開けた", "ja"), ["不是日文的字：门"])

    def test_bare_particle_after_a_name(self):
        self.assertEqual(langs.script_errors("^은(는) 죽었다", "ko"), [])
        self.assertEqual(langs.script_errors("^는 죽었다", "ko"), ["助詞要寫成兩種：^는"])
        self.assertEqual(langs.script_errors("*를 샀다", "ko"), ["助詞要寫成兩種：*를"])


class Font(unittest.TestCase):
    def test_every_letter_a_name_may_use(self):
        glyph = lambda code: f"{code:04X}:" + "00" * 32
        hexes = "\n".join(map(glyph, (0x3042, 0x30FC, 0x9580, 0xAC00, 0xD7A3, 0x1100, 0x0416)))
        self.assertEqual(font.letters(hexes), "あー門가힣")


class Options(unittest.TestCase):
    def test_same_option_same_translation(self):
        # 畫面上一次印一個選項，同一個選項有兩種譯文時分不出來，會留英文（docs/spec/007 第 8 點）
        a = "msg:M:1:body\t go back/ offer him money\t戻る/ 金を渡す\tdraft\t\n"
        b = "msg:M:2:body\t Offer him money./ attack\t金を差し出す/ 攻撃\tdraft\t\n"
        self.assertEqual(uukcheck.option_conflicts({"m": HEAD + a + b}), ["m 第 3 行 選項與 m 第 2 行 的譯文不同：offer him money"])
        self.assertEqual(uukcheck.option_conflicts({"m": HEAD + a + b.replace("金を差し出す", "金を渡す")}), [])
        self.assertEqual(uukcheck.option_conflicts({"m": HEAD + a + b.replace("/ 攻撃", "")}), [], "選項數不同時不拆")


class Assemble(unittest.TestCase):
    def test_right_aligned_labels_keep_their_edge(self):
        self.assertEqual(langs.pad("技能レベル：", "     技能等級："), "   技能レベル：")
        self.assertEqual(langs.pad("扉", "暗門："), "扉")

    def test_rows_follow_the_chinese_file(self):
        rows = HEAD + "k:1\tDoor\t門\tdraft\t說明\nk:2\tX\t\tskip\t檔名\nk:3\ts\t\tblank\t\n"
        text, errors = langs.assemble(rows, {"k:1": ("扉", "")}, "ja")
        self.assertEqual(text, HEAD + "k:1\tDoor\t扉\tdraft\t\nk:2\tX\t\tskip\t檔名\nk:3\ts\t\tblank\t\n")
        self.assertEqual(errors, [])
        self.assertEqual(langs.assemble(rows, {}, "ja")[1], ["沒有譯文：k:1"])
        self.assertEqual(langs.assemble(rows, {"k:1": ("扉", ""), "k:9": ("x", "")}, "ja")[1], ["多出來的 key：k:9"])


if __name__ == "__main__":
    unittest.main()
