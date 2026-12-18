import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import record_store


class TestRecordStoreReadWrite(unittest.TestCase):
    def test_missing_file_returns_empty_list_in_strict_mode(self):
        with TemporaryDirectory() as temp_dir:
            filepath = Path(temp_dir) / "missing.json"

            self.assertEqual(record_store.read_records(filepath, strict=True), [])

    def test_strict_read_rejects_invalid_or_non_list_json_without_changes(self):
        cases = ("{broken", '{"records": []}')

        for original in cases:
            with self.subTest(original=original), TemporaryDirectory() as temp_dir:
                filepath = Path(temp_dir) / "records.json"
                filepath.write_text(original, encoding="utf-8")

                with self.assertRaises(ValueError):
                    record_store.read_records(filepath, strict=True)

                self.assertEqual(filepath.read_text(encoding="utf-8"), original)

    def test_lenient_read_returns_empty_list_for_invalid_json(self):
        with TemporaryDirectory() as temp_dir:
            filepath = Path(temp_dir) / "records.json"
            filepath.write_text("{broken", encoding="utf-8")

            self.assertEqual(record_store.read_records(filepath), [])

    def test_read_rejects_lists_containing_non_dictionary_items(self):
        with TemporaryDirectory() as temp_dir:
            filepath = Path(temp_dir) / "records.json"
            filepath.write_text('[{"valid": true}, 42]', encoding="utf-8")

            with self.assertRaises(ValueError) as raised:
                record_store.read_records(filepath, strict=True)

            self.assertIn(str(filepath), str(raised.exception))
            self.assertIn("dictionary", str(raised.exception).lower())
            self.assertEqual(record_store.read_records(filepath), [])

    def test_replace_rejects_lists_containing_non_dictionary_items(self):
        with TemporaryDirectory() as temp_dir:
            filepath = Path(temp_dir) / "records.json"

            with self.assertRaises(ValueError):
                record_store.replace_records(filepath, [{"valid": True}, None])

            self.assertFalse(filepath.exists())

    def test_replace_creates_parent_and_round_trips_unicode_records(self):
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir) / "missing" / "parent"
            filepath = directory / "records.json"
            records = [
                {"question": "事业发展如何？", "details": {"lines": [1, 0, 1]}},
                {"question": "平安"},
            ]

            record_store.replace_records(filepath, records)

            self.assertTrue(directory.is_dir())
            self.assertEqual(record_store.read_records(filepath, strict=True), records)
            self.assertIn("事业发展如何？", filepath.read_text(encoding="utf-8"))
            self.assertEqual(list(directory.glob(".liuyao_records_*.tmp")), [])

    def test_failed_replace_preserves_original_and_removes_temporary_file(self):
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            filepath = directory / "records.json"
            original = json.dumps([{"question": "original"}], ensure_ascii=False)
            filepath.write_text(original, encoding="utf-8")

            with patch("record_store.os.replace", side_effect=OSError("replace failed")):
                with self.assertRaises(OSError):
                    record_store.replace_records(filepath, [{"question": "new"}])

            self.assertEqual(filepath.read_text(encoding="utf-8"), original)
            self.assertEqual(list(directory.glob(".liuyao_records_*.tmp")), [])

    def test_interrupted_replace_preserves_original_and_removes_temporary_file(self):
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            filepath = directory / "records.json"
            original = json.dumps([{"question": "original"}])
            filepath.write_text(original, encoding="utf-8")

            with patch(
                "record_store.os.replace",
                side_effect=KeyboardInterrupt("interrupted"),
            ):
                with self.assertRaises(KeyboardInterrupt):
                    record_store.replace_records(filepath, [{"question": "new"}])

            self.assertEqual(filepath.read_text(encoding="utf-8"), original)
            self.assertEqual(list(directory.glob(".liuyao_records_*.tmp")), [])


class TestRecordStoreMutations(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.directory = Path(self.temp_dir.name)
        self.filepath = self.directory / "records.json"
        self.records = [
            {
                "timestamp": "2026-08-28 12:34:56",
                "question": "第一问",
                "note": "原备注一",
                "details": {"lines": [1, 0, 1]},
            },
            {
                "timestamp": "2026-08-28 12:34:56",
                "question": "第二问",
                "note": "原备注二",
                "details": {"lines": [0, 1, 0]},
            },
            {
                "timestamp": "2026-08-28 12:35:00",
                "question": "第三问",
                "note": "原备注三",
                "details": {"lines": [1, 1, 1]},
            },
        ]
        record_store.replace_records(self.filepath, self.records)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_update_uses_index_and_snapshot_for_same_second_records(self):
        updated = record_store.update_record_note(
            self.filepath,
            1,
            self.records[1],
            "只更新第二条",
        )

        saved = record_store.read_records(self.filepath, strict=True)
        expected = json.loads(json.dumps(self.records, ensure_ascii=False))
        expected[1]["note"] = "只更新第二条"
        self.assertEqual(saved, expected)
        self.assertEqual(updated, expected[1])
        updated["details"]["lines"][0] = 99
        self.assertEqual(
            record_store.read_records(self.filepath, strict=True),
            expected,
        )

    def test_update_rejects_snapshot_mismatch_without_changing_file(self):
        original = self.filepath.read_bytes()
        mismatched = dict(self.records[1], question="已被其他操作修改")

        with self.assertRaises(record_store.RecordConflictError) as raised:
            record_store.update_record_note(
                self.filepath,
                1,
                mismatched,
                "不应保存",
            )

        self.assertIn("变化", str(raised.exception))
        self.assertEqual(self.filepath.read_bytes(), original)

    def test_update_rejects_invalid_indexes_without_changing_file(self):
        for index in (-1, len(self.records), True):
            with self.subTest(index=index):
                original = self.filepath.read_bytes()

                with self.assertRaises(record_store.RecordConflictError):
                    record_store.update_record_note(
                        self.filepath,
                        index,
                        self.records[0],
                        "不应保存",
                    )

                self.assertEqual(self.filepath.read_bytes(), original)

    def test_update_rejects_non_string_note_without_changing_file(self):
        original = self.filepath.read_bytes()

        with self.assertRaises(ValueError):
            record_store.update_record_note(
                self.filepath,
                0,
                self.records[0],
                None,
            )

        self.assertEqual(self.filepath.read_bytes(), original)

    def test_delete_removes_only_target_and_preserves_order(self):
        deleted = record_store.delete_record(
            self.filepath,
            1,
            self.records[1],
        )

        self.assertEqual(deleted, self.records[1])
        deleted["details"]["lines"][0] = 99
        self.assertEqual(
            record_store.read_records(self.filepath, strict=True),
            [self.records[0], self.records[2]],
        )

    def test_delete_rejects_conflicts_and_invalid_indexes_without_changes(self):
        nested_mismatch = json.loads(json.dumps(self.records[1], ensure_ascii=False))
        nested_mismatch["details"]["lines"][0] = 99
        cases = (
            (1, nested_mismatch),
            (-1, self.records[0]),
            (len(self.records), self.records[0]),
            (True, self.records[1]),
            (0.0, self.records[0]),
            ("0", self.records[0]),
        )

        for index, snapshot in cases:
            with self.subTest(index=index, snapshot=snapshot):
                original = self.filepath.read_bytes()

                with self.assertRaises(record_store.RecordConflictError):
                    record_store.delete_record(self.filepath, index, snapshot)

                self.assertEqual(self.filepath.read_bytes(), original)

    def test_append_returns_original_index_and_copies_input(self):
        record = {
            "question": "追加问题",
            "details": {"lines": [1, 0, 0]},
        }

        index = record_store.append_record(self.filepath, record)
        record["details"]["lines"][0] = 99

        self.assertEqual(index, len(self.records))
        saved = record_store.read_records(self.filepath, strict=True)
        self.assertEqual(saved[-1]["details"]["lines"], [1, 0, 0])

    def test_append_rejects_non_dictionary_without_changing_file(self):
        original = self.filepath.read_bytes()

        with self.assertRaises(ValueError):
            record_store.append_record(self.filepath, ["not", "a", "dict"])

        self.assertEqual(self.filepath.read_bytes(), original)

    def test_clear_deletes_existing_file_and_accepts_missing_file(self):
        self.assertTrue(record_store.clear_records_file(self.filepath))
        self.assertFalse(self.filepath.exists())
        self.assertTrue(record_store.clear_records_file(self.filepath))

    def test_clear_returns_false_when_delete_fails(self):
        with patch("record_store.os.unlink", side_effect=OSError("delete failed")):
            self.assertFalse(record_store.clear_records_file(self.filepath))

        self.assertTrue(self.filepath.exists())

    def test_backup_is_deeply_equal_to_source(self):
        backup_path = self.directory / "backup" / "records.json"

        record_store.backup_records(self.filepath, backup_path)

        self.assertEqual(
            record_store.read_records(backup_path, strict=True),
            self.records,
        )

    def test_backup_rejects_invalid_source_and_preserves_destination(self):
        backup_path = self.directory / "backup.json"
        original_backup = b'[{"question": "existing backup"}]'
        invalid_sources = (
            b"{broken",
            b'{"records": []}',
            b'[{"valid": true}, 42]',
        )

        for invalid_source in invalid_sources:
            with self.subTest(invalid_source=invalid_source):
                self.filepath.write_bytes(invalid_source)
                backup_path.write_bytes(original_backup)

                with self.assertRaises(ValueError):
                    record_store.backup_records(self.filepath, backup_path)

                self.assertEqual(backup_path.read_bytes(), original_backup)


class TestRecordStoreCsvExport(unittest.TestCase):
    def test_csv_has_bom_fixed_header_and_chinese_row(self):
        with TemporaryDirectory() as temp_dir:
            csv_path = Path(temp_dir) / "records.csv"

            record_store.export_csv(
                csv_path,
                ["时间", "问题"],
                [["2026-08-28", "中文问题"]],
            )

            raw = csv_path.read_bytes()
            text = raw.decode("utf-8-sig")
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
            self.assertEqual(text.splitlines(), ["时间,问题", "2026-08-28,中文问题"])

    def test_csv_replaces_existing_file_and_removes_temporary_file(self):
        with TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            csv_path = directory / "records.csv"
            csv_path.write_bytes(b"old csv")

            record_store.export_csv(csv_path, ["列"], [["新值"]])

            self.assertEqual(csv_path.read_text(encoding="utf-8-sig").splitlines(), ["列", "新值"])
            self.assertEqual(list(directory.glob(".records.csv.*.tmp")), [])

    def test_csv_replace_failures_preserve_original_and_remove_temp(self):
        failures = (
            KeyboardInterrupt("interrupted"),
            OSError("replace failed"),
        )

        for failure in failures:
            with self.subTest(failure=type(failure).__name__), TemporaryDirectory() as temp_dir:
                directory = Path(temp_dir)
                csv_path = directory / "records.csv"
                original = b"original csv"
                csv_path.write_bytes(original)

                with patch("record_store.os.replace", side_effect=failure):
                    with self.assertRaises(type(failure)):
                        record_store.export_csv(csv_path, ["列"], [["新值"]])

                self.assertEqual(csv_path.read_bytes(), original)
                self.assertEqual(list(directory.glob(".records.csv.*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
