import unittest
from own_model.wave2.collect_codesearchnet import normalize, REVISION, DATASET

class CollectorTests(unittest.TestCase):
    def sample(self):
        return {
            "text": "def add(a, b): return a + b",
            "url": "https://github.com/example/repo/blob/abcdef1234567890/src/a.py",
            "license_source": "https://github.com/example/repo/blob/main/LICENSE",
            "repo": "example/repo", "license": "MIT", "license_class": "permissive",
            "split": "train", "id": "row-1", "language": "python"
        }
    def test_normalizes_with_pinned_provenance(self):
        row = normalize(self.sample(), "train")
        self.assertIsNotNone(row)
        self.assertEqual(row["source_id"], "codesearchnet-mit")
        self.assertEqual(row["revision"], "abcdef1234567890")
        self.assertEqual(row["dataset"], DATASET)
        self.assertEqual(row["dataset_revision"], REVISION)
        self.assertEqual(row["rights_review"]["status"], "pending_manual_review")
        self.assertFalse(row["safety"]["pii_reviewed"])
    def test_rejects_non_mit(self):
        row = self.sample(); row["license"] = "GPL-3.0"
        self.assertIsNone(normalize(row, "train"))
    def test_rejects_email_and_secret(self):
        row = self.sample(); row["text"] += " contact user@example.com"
        self.assertIsNone(normalize(row, "train"))
        row = self.sample(); row["text"] += " api_key=abcdefghijklmnop"
        self.assertIsNone(normalize(row, "train"))
    def test_rejects_unpinned_source_url(self):
        row = self.sample(); row["url"] = "https://github.com/example/repo/blob/main/a.py"
        self.assertIsNone(normalize(row, "train"))

    def test_balanced_language_targets(self):
        from own_model.wave2.collect_codesearchnet import balanced_language_targets
        self.assertEqual(balanced_language_targets(8), {
            "python": 2, "go": 2, "java": 2, "ruby": 2
        })
        self.assertEqual(sum(balanced_language_targets(100000).values()), 100000)

    def test_collect_scans_past_first_language_and_writes_valid_jsonl(self):
        import json, sys, tempfile, types
        from pathlib import Path
        from unittest.mock import patch
        from own_model.wave2.collect_codesearchnet import collect

        records = []
        for language in ("python", "go", "java", "ruby"):
            for split in ("train", "validation", "test"):
                for index in range(3):
                    revision = (f"{language}{split}{index}".encode().hex() + "a" * 40)[:40]
                    records.append({
                        "text": f"{language} sample {split} unique function {index}",
                        "url": f"https://github.com/example/{language}/blob/{revision}/src/sample",
                        "license_source": f"https://github.com/example/{language}/blob/main/LICENSE",
                        "repo": f"example/{language}", "license": "MIT",
                        "license_class": "permissive", "split": split,
                        "id": f"{language}-{split}-{index}", "language": language
                    })
        fake_datasets = types.ModuleType("datasets")
        fake_datasets.load_dataset = lambda *args, **kwargs: iter(records)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules, {"datasets": fake_datasets}):
            report = collect(Path(tmp), train_target=4, validation_target=4, test_target=4)
            self.assertTrue(report["collection_complete"], report)
            for split in ("train", "validation", "test"):
                self.assertEqual(report["collected_by_language"][split], {
                    "python": 1, "go": 1, "java": 1, "ruby": 1
                })
                rows = [json.loads(line) for line in (Path(tmp) / f"{split}.jsonl").read_text().splitlines()]
                self.assertEqual(len(rows), 4)

if __name__ == "__main__":
    unittest.main()
