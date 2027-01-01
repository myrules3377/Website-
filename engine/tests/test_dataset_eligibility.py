import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from own_model.dataset_eligibility import _language, _private_or_pii, _verify_shard_checksums, main, run_gate


class DatasetEligibilityGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.records = self.root / "records.jsonl"
        self.licences = self.root / "licences.jsonl"
        self.licence_dir = self.root / "licence-files"
        self.licence_dir.mkdir()
        self.audit = self.root / "audit.json"
        self.output = self.root / "out"
        self.repo_names = [f"owner/repo-{i}" for i in range(120)]
        self.audit.write_text(json.dumps({
            "dataset": "unit-test-fixture",
            "shards_expected": 1,
            "shards_downloaded_and_processed": 1,
            "malformed_records": 0,
            "unique_repository_names": len(self.repo_names),
            "licence_collection_complete": True,
            "valid_json_records": 4,
        }), encoding="utf-8")
        self.licence = {
            "status": "LICENSE_FOUND",
            "spdx_id": "CC0-1.0",
            "html_url": "https://github.com/owner/repo/blob/main/LICENSE",
            "license_file_saved": True,
            "license_file_sha256": hashlib.sha256(b"CC0 test licence text").hexdigest(),
            "review_status": "approved",
            "reviewed_by": "Adult reviewer",
            "reviewed_at": "2026-12-31T12:00:00Z",
            "review_notes": "Verified repository licence and provenance.",
        }
        licence_rows = [dict(self.licence, repo_name=repo) for repo in self.repo_names]
        for repo in self.repo_names:
            safe_name = repo.replace("/", "_")
            repo_suffix = hashlib.sha256(repo.encode("utf-8")).hexdigest()[:16]
            (self.licence_dir / f"{safe_name}-{repo_suffix}.LICENSE").write_text("CC0 test licence text", encoding="utf-8")
        self.licences.write_text(
            "".join(json.dumps(item) + "\n" for item in licence_rows), encoding="utf-8"
        )
        samples = [
            ("This is a detailed English programming lesson about writing safe code and testing functions with clear examples for beginners who are learning software development and debugging practices.", "english-or-other", "README.md", "text/plain"),
            ("Mujhe Python code samjhao aur example do.", "roman-urdu", "notes.txt", "text/plain"),
            ("یہ ایک اردو زبان کا پروگرامنگ سبق ہے۔", "urdu-script", "notes.txt", "text/plain"),
            ("def add(a, b): return a + b", "programming-code", "calculator.py", "text/x-script.python"),
        ]
        rows = []
        for i in range(120):
            text, language, filename, mime = samples[i] if i < len(samples) else (
                f"Unique record {i} {hashlib.sha256(str(i).encode()).hexdigest()} explains a distinct technical concept.",
                "english-or-other", "README.md", "text/plain",
            )
            rows.append({
                "text": text,
                "meta": {
                    "repo_name": self.repo_names[i],
                    "language": language,
                    "file_name": filename,
                    "mime_type": mime,
                    "repo_language": "Python",
                },
            })
        rows.append(dict(rows[0]))
        rows.append({
            "text": rows[0]["text"].replace("detailed", "comprehensive"),
            "meta": dict(rows[0]["meta"]),
        })
        self._write_records(rows)

    def tearDown(self):
        self.temp.cleanup()

    def _write_records(self, rows):
        self.records.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        audit = json.loads(self.audit.read_text(encoding="utf-8"))
        audit["valid_json_records"] = len(rows)
        self.audit.write_text(json.dumps(audit), encoding="utf-8")

    def test_all_six_gates_pass_and_publish_repo_grouped_splits(self):
        report = run_gate(self.records, self.licences, self.audit, self.output,
                          min_records=4, min_language_count=1, licence_dir=self.licence_dir)
        self.assertEqual(report["decision"], "ELIGIBLE_FOR_SEPARATE_HUMAN_TRAINING_APPROVAL")
        self.assertEqual(len(report["gates"]), 6)
        self.assertTrue(all(gate["passed"] for gate in report["gates"].values()))
        self.assertEqual(report["counts"]["exact_duplicates"], 1)
        self.assertEqual(report["counts"]["near_duplicates"], 1)
        repo_split = {}
        for split in ("train", "validation", "test"):
            split_path = self.output / f"{split}.jsonl"
            self.assertTrue(split_path.is_file())
            for line in split_path.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                repo = row["attribution"]
                self.assertNotIn(repo, repo_split)
                repo_split[repo] = split
        self.assertEqual(set(repo_split.values()), {"train", "validation", "test"})

    def test_missing_reviewer_blocks_and_publishes_no_splits(self):
        licence_rows = [dict(self.licence, repo_name=repo) for repo in self.repo_names]
        licence_rows[0]["review_status"] = "pending_human_review"
        self.licences.write_text(
            "".join(json.dumps(item) + "\n" for item in licence_rows), encoding="utf-8"
        )
        report = run_gate(self.records, self.licences, self.audit, self.output,
                          min_records=1, min_language_count=1, licence_dir=self.licence_dir)
        self.assertEqual(report["decision"], "BLOCKED")
        self.assertFalse(report["gates"]["2_licence_and_human_review"]["passed"])
        self.assertFalse((self.output / "train.jsonl").exists())

    def test_missing_saved_licence_evidence_blocks(self):
        licence_rows = [dict(self.licence, repo_name=repo) for repo in self.repo_names]
        licence_rows[0]["license_file_saved"] = False
        self.licences.write_text(
            "".join(json.dumps(item) + "\n" for item in licence_rows), encoding="utf-8"
        )
        report = run_gate(self.records, self.licences, self.audit, self.output,
                          min_records=1, min_language_count=1, licence_dir=self.licence_dir)
        self.assertFalse(report["gates"]["2_licence_and_human_review"]["passed"])
        self.assertFalse((self.output / "train.jsonl").exists())

    def test_missing_saved_licence_file_blocks(self):
        repo = self.repo_names[0]
        safe_name = repo.replace("/", "_")
        repo_suffix = hashlib.sha256(repo.encode("utf-8")).hexdigest()[:16]
        (self.licence_dir / f"{safe_name}-{repo_suffix}.LICENSE").unlink()
        report = run_gate(self.records, self.licences, self.audit, self.output,
                          min_records=1, min_language_count=1, licence_dir=self.licence_dir)
        self.assertFalse(report["gates"]["2_licence_and_human_review"]["passed"])
        self.assertFalse((self.output / "train.jsonl").exists())

    def test_privacy_flags_are_rejected_before_splitting(self):
        self._write_records([
            {"text": "Contact person@example.com for this example.",
             "meta": {"repo_name": self.repo_names[0]}},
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

    def test_cli_forwards_licence_directory_and_shard_manifest(self):
        args = [
            "dataset_eligibility.py",
            "--records", str(self.records),
            "--licence-index", str(self.licences),
            "--licence-dir", str(self.licence_dir),
            "--shard-checksums", str(self.root / "shards.sha256"),
            "--audit-report", str(self.audit),
            "--output", str(self.output),
            "--min-records", "1",
            "--min-language-count", "1",
        ]
        with patch("sys.argv", args), patch(
            "own_model.dataset_eligibility.run_gate",
            return_value={"gates": {"all": {"passed": True}}},
        ) as gate:
            self.assertEqual(main(), 0)
        self.assertEqual(gate.call_args.args[6], self.licence_dir)
        self.assertEqual(gate.call_args.args[7], self.root / "shards.sha256")

    def test_shard_manifest_rejects_modified_or_unlisted_shards(self):
        shard_dir = self.root / "shards"
        shard_dir.mkdir()
        shard = shard_dir / "part-0.jsonl.zst"
        shard.write_bytes(b"pinned shard bytes")
        manifest = self.root / "shards.sha256"
        digest = hashlib.sha256(shard.read_bytes()).hexdigest()
        manifest.write_text(f"{digest}  /tmp/part-0.jsonl.zst\n", encoding="utf-8")
        audit = {
            "shards_expected": 1,
            "shards_manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        }
        self.assertTrue(_verify_shard_checksums(shard_dir, manifest, audit))
        shard.write_bytes(b"tampered shard bytes")
        self.assertFalse(_verify_shard_checksums(shard_dir, manifest, audit))
        (shard_dir / "unexpected.jsonl.zst").write_bytes(b"extra")
        self.assertFalse(_verify_shard_checksums(shard_dir, manifest, audit))

    def test_repository_language_does_not_misclassify_readme_as_code(self):
        meta = {"repo_language": "Python", "file_name": "README.md", "mime_type": "text/plain"}
        self.assertEqual(_language("This README explains how the project works.", meta), "english-or-other")

    def test_code_file_is_classified_as_programming(self):
        meta = {"repo_language": "Python", "file_name": "main.py", "mime_type": "text/plain"}
        self.assertEqual(_language("def add(a, b): return a + b", meta), "programming-code")


if __name__ == "__main__":
    unittest.main()

    def test_privacy_scanner_catches_urls_handles_unicode_and_nested_metadata(self):
        cases = [
            ({"text": "clean text", "meta": {"nested": ["visit https://example.org"]}}, "url"),
            ({"text": "clean text", "meta": {"contact": {"handle": "@sample_user"}}}, "social_handle"),
            ({"text": "damaged \\ufffd text", "meta": {}}, "unicode_replacement_character"),
            ({"text": "clean text", "meta": {"items": ["person@example.org"]}}, "email"),
        ]
        for value, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(_private_or_pii(value), expected)
\n