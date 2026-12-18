import unittest

from reading_views import build_changed_text, build_hexagram_text, build_overview


class TestReadingViews(unittest.TestCase):
    def test_overview_keeps_bottom_to_top_line_values(self):
        text = build_overview([1, 1, 1, 1, 1, 1], [0], "事业")
        self.assertIn("占问：事业", text)
        self.assertIn("爻值（初至上）：9 7 7 7 7 7", text)
        self.assertIn("本卦：乾卦", text)
        self.assertIn("动爻：第 1 爻", text)
        self.assertIn("之卦：姤卦", text)

    def test_hexagram_text_contains_classics_and_changing_marker(self):
        text = build_hexagram_text([1, 1, 1, 1, 1, 1], [0])
        self.assertIn("卦辞：", text)
        self.assertIn("象辞：", text)
        self.assertIn("彖辞：", text)
        self.assertIn("初九: 潜龙勿用。 [动爻]", text)

    def test_changed_text_has_stable_empty_state(self):
        text = build_changed_text([0, 0, 0, 0, 0, 0], [])
        self.assertEqual(text, "【变卦】\n\n本卦没有动爻，无变卦。")

    def test_changed_text_names_each_change(self):
        text = build_changed_text([1, 1, 1, 1, 1, 1], [0])
        self.assertIn("【变卦：姤卦】", text)
        self.assertIn("初九: 阳变阴", text)


if __name__ == "__main__":
    unittest.main()
