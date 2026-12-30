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

if __name__ == "__main__":
    unittest.main()
