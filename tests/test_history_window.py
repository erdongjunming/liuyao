import unittest
from datetime import datetime

from history_window import (
    CSV_FIELDS,
    filter_records,
    find_record_reference,
    record_to_csv_row,
    validate_record_for_restore,
    format_record_detail,
)


def make_record(timestamp, question, note="", name="乾", changed="乾"):
    return {
        "timestamp": timestamp,
        "question": question,
        "note": note,
        "original": {
            "name": name,
            "binary": "111111",
            "hexagram_list": [1, 1, 1, 1, 1, 1],
            "changing_lines": [0],
        },
        "changed": {"name": changed, "binary": "011111"},
    }


class TestHistoryHelpers(unittest.TestCase):
    def test_query_keeps_original_indexes(self):
        records = [
            make_record("2026-08-01T10:00:00", "工作", name="乾"),
            make_record("2026-08-28T10:00:00", "出行", note="工作复盘", name="坤"),
        ]
        result = filter_records(records, query="工作")
        self.assertEqual([index for index, _ in result], [0, 1])

    def test_period_excludes_invalid_timestamp(self):
        records = [
            make_record("bad", "旧记录"),
            make_record("2026-08-27T10:00:00", "新记录"),
        ]
        now = datetime(2026, 8, 28, 12, 0, 0)
        self.assertEqual(len(filter_records(records, period="all", now=now)), 2)
        self.assertEqual(
            [record["question"] for _, record in
             filter_records(records, period="7_days", now=now)],
            ["新记录"],
        )

    def test_find_reference_searches_from_end(self):
        record = make_record("2026-08-28T10:00:00", "同一记录")
        self.assertEqual(find_record_reference([record, record], record)[0], 1)

    def test_restore_returns_copies(self):
        record = make_record("2026-08-28T10:00:00", "工作")
        hexagram, changing, question = validate_record_for_restore(record)
        hexagram[0] = 0
        changing.append(5)
        self.assertEqual(record["original"]["hexagram_list"], [1] * 6)
        self.assertEqual(record["original"]["changing_lines"], [0])
        self.assertEqual(question, "工作")

    def test_csv_row_uses_bottom_to_top_6789_values(self):
        row = record_to_csv_row(make_record("2026-08-28T10:00:00", "工作"))
        self.assertEqual(row[CSV_FIELDS.index("爻值（初至上）")], "9 7 7 7 7 7")
        self.assertEqual(row[CSV_FIELDS.index("动爻")], "1")

    def test_incomplete_record_can_still_show_detail(self):
        text = format_record_detail({"timestamp": "bad", "question": "旧数据"})
        self.assertIn("问题：旧数据", text)
        self.assertIn("本卦：未知", text)

    def test_invalid_record_cannot_restore(self):
        with self.assertRaises(ValueError):
            validate_record_for_restore({"original": {"hexagram_list": [1, 0]}})


if __name__ == "__main__":
    unittest.main()
