import json
import tempfile
import unittest
from pathlib import Path

from own_model.dataset_eligibility import run_gate


class DatasetEligibilityGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.records = self.root / "records.jsonl"
        self.licences = self.root / "licences.jsonl"
        self.audit = self.root / "audit.json"
        self.output = self.root / "out"
        self.audit.write_text(json.dumps({
            "shards_expected": 1,
            "shards_downloaded_and_processed": 1,
            "malformed_records": 0,
            "unique_repository_names": 1,
            "licence_collection_complete": True,
            "valid_json_records": 4,
        }), encoding="utf-8")
        self.licence = {
            "repo_name": "owner/repo",
            "status": "LICENSE_FOUND",
            "spdx_id": "CC0-1.0",
            "html_url": "https://github.com/owner/repo/blob/main/LICENSE",
            "review_status": "approved",
            "reviewed_by": "Adult reviewer",
            "reviewed_at": "2026-12-31T12:00:00Z",
            "review_notes": "Verified repository licence and provenance.",
        }
        self.licences.write_text(json.dumps(self.licence) + "\n", encoding="utf-8")
        import hashlib
        rows = []
        samples = [
            ("This is a detailed English programming lesson about writing safe code and testing functions with clear examples for beginners who are learning software development and debugging practices.", "english-or-other"),
            ("Mujhe Python code samjhao aur example do.", "roman-urdu"),
            ("یہ ایک اردو زبان کا پروگرامنگ سبق ہے۔", "urdu-script"),
            ("def add(a, b): return a + b", "programming-code"),
        ]
        for i in range(120):
            text, language = samples[i] if i < len(samples) else (
                f"Unique record {i} {hashlib.sha256(str(i).encode()).hexdigest()} explains a distinct technical concept.",
                "english-or-other",
            )
            rows.append({"text": text, "meta": {"repo_name": "owner/repo", "language": language}})
        rows.append(dict(rows[0]))
        rows.append({"text": rows[0]["text"].replace("detailed", "comprehensive"),
                     "meta": {"repo_name": "owner/repo", "language": "english-or-other"}})
        self._write_records(rows)

    def tearDown(self):
        self.temp.cleanup()

    def _write_records(self, rows):
        self.records.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                                encoding="utf-8")
        audit = json.loads(self.audit.read_text(encoding="utf-8"))
        audit["valid_json_records"] = len(rows)
        self.audit.write_text(json.dumps(audit), encoding="utf-8")

    def test_all_six_gates_pass_and_publish_splits(self):
        report = run_gate(self.records, self.licences, self.audit, self.output,
                          min_records=4, min_language_count=1)
        self.assertEqual(report["decision"], "ELIGIBLE_FOR_SEPARATE_HUMAN_TRAINING_APPROVAL")
        self.assertEqual(len(report["gates"]), 6)
        self.assertTrue(all(gate["passed"] for gate in report["gates"].values()))
        self.assertEqual(report["counts"]["exact_duplicates"], 1)
        self.assertEqual(report["counts"]["near_duplicates"], 1)
        for split in ("train", "validation", "test"):
            self.assertTrue((self.output / f"{split}.jsonl").is_file())

    def test_missing_reviewer_blocks_and_publishes_no_splits(self):
        licence = dict(self.licence, review_status="pending_human_review")
        self.licences.write_text(json.dumps(licence) + "\n", encoding="utf-8")
        report = run_gate(self.records, self.licences, self.audit, self.output,
                          min_records=1, min_language_count=1)
        self.assertEqual(report["decision"], "BLOCKED")
        self.assertFalse(report["gates"]["2_licence_and_human_review"]["passed"])
        self.assertFalse((self.output / "train.jsonl").exists())

    def test_privacy_flags_are_rejected_before_splitting(self):
        self._write_records([
            {"text": "Contact person@example.com for this example.", "meta": {"repo_name": "owner/repo"}},
        ])
        report = run_gate(self.records, self.licences, self.audit, self.output,
                          min_records=1, min_language_count=1)
        self.assertEqual(report["counts"]["privacy_rejected_email"], 1)
        self.assertEqual(report["counts"]["unique_eligible_records"], 0)
        self.assertEqual(report["decision"], "BLOCKED")

    def test_incomplete_audit_and_record_scan_fail_closed(self):
        audit = json.loads(self.audit.read_text(encoding="utf-8"))
        audit["licence_collection_complete"] = False
        audit["valid_json_records"] = 999
        self.audit.write_text(json.dumps(audit), encoding="utf-8")
        report = run_gate(self.records, self.licences, self.audit, self.output,
                          min_records=1, min_language_count=1)
        self.assertFalse(report["gates"]["1_audit_completeness"]["passed"])
        self.assertFalse(report["gates"]["3_privacy_screening"]["passed"])
        self.assertFalse(report["gates"]["4_exact_and_near_deduplication"]["passed"])
        self.assertEqual(report["decision"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
