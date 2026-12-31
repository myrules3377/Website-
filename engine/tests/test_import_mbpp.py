import unittest

from own_model.import_mbpp import convert_rows


class MBPPImportTests(unittest.TestCase):
    def test_only_official_training_ids_are_imported(self):
        rows = [
            {"task_id": 600, "text": "held out", "code": "def f(): return 0", "test_list": ["assert f() == 0"]},
            {"task_id": 601, "text": "return two", "code": "def f():\n    return 2", "test_list": ["assert f() == 2"]},
            {"task_id": 974, "text": "return three", "code": "def g():\n    return 3", "test_list": ["assert g() == 3"]},
            {"task_id": 975, "text": "held out", "code": "def h(): return 4", "test_list": ["assert h() == 4"]},
        ]
        records, skipped = convert_rows(rows, minimum_accepted=2)
        self.assertEqual([item["source_record_id"] for item in records], ["mbpp-601", "mbpp-974"])
        self.assertEqual(skipped["outside_official_train_split"], 2)
        self.assertTrue(all(item["license"] == "CC-BY-4.0" for item in records))
        self.assertTrue(all(item["license_review_status"] == "pending_human_review" for item in records))
        self.assertTrue(all(item["license_evidence_url"].startswith("https://") for item in records))

    def test_rejects_duplicate_task_ids(self):
        row = {"task_id": 601, "text": "task", "code": "def f():\n    return 1", "test_list": ["assert f() == 1"]}
        with self.assertRaises(ValueError):
            convert_rows([row, row])

    def test_rejects_invalid_code_and_enforces_minimum(self):
        rows = [
            {"task_id": 601, "text": "broken", "code": "def broken(:", "test_list": ["assert True"]},
        ]
        with self.assertRaises(ValueError):
            convert_rows(rows)


if __name__ == "__main__":
    unittest.main()

    def test_review_timestamp_must_include_timezone(self):
        from own_model.import_mbpp import _valid_review_timestamp

        self.assertTrue(_valid_review_timestamp("2026-12-31T12:30:00Z"))
        self.assertTrue(_valid_review_timestamp("2026-12-31T12:30:00+05:00"))
        self.assertFalse(_valid_review_timestamp("2026-12-31T12:30:00"))
        self.assertFalse(_valid_review_timestamp("not-a-timestamp"))

