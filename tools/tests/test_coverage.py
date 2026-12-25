# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
"""覆蓋率統計的驗收。"""
import unittest

import coverage


class Coverage(unittest.TestCase):
    def test_both_log_formats(self):
        got = set(coverage.seen_in(["  E the door opens（還是英文）\n", '0\t0,1\t7/1\t走進\t訊息中\t" the hall. "\n',
                                    "  C 24,150 門開了\n", '0\t0,1\t7/1\t走進\t印中\t"~Map"\n']))
        self.assertEqual(got, {"the door opens", "the hall"})

    def test_names_fill_symbols_but_other_words_do_not_match(self):
        hit = coverage.matcher({"sam finds a loose brick he pushes it", "the door closes behind you"})
        self.assertTrue(hit("\x7f finds a loose brick.[ pushes it"))
        self.assertTrue(hit(" the door closes behind you"))
        self.assertFalse(hit(" the door closes"))
        self.assertFalse(hit("\x7f finds a lever.[ pushes it"))
        self.assertFalse(hit("\x7f finds a loose brick"))  # 只是另一句的前半

    def test_english_left_on_screen_by_place(self):
        got = list(coverage.english_in(["  印英 191,54 wand\n", "    印英 178,54 A\n", "  印英 38,6 Frodo\n",
                                        "  印英 80,154 @@NO@LEFT@@\n", "  C 191,63 鏡子\n"]))
        self.assertEqual(got, [((191, 54), "wand")])


if __name__ == "__main__":
    unittest.main()
