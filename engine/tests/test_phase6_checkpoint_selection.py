"""Unit tests for single-checkpoint selection."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from own_model.select_phase6_checkpoint import select_checkpoint


def make_candidate(root: Path, name: str, loss: float, *, validation_sha: str = "val-sha") -> Path:
    model_dir = root / name
    model_dir.mkdir(parents=True)
    manifest = {
        "model_config": {"architecture": "test-transformer", "width": 8},
        "tokenizer_sha256": "token-sha",
        "training_data": {"sha256": "train-sha"},
        "validation_data": {"sha256": validation_sha},
        "validation": {"average_completion_cross_entropy": loss},
        "training": {"total_steps": 6000},
        "architecture": "test-transformer",
    }
    (model_dir / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (model_dir / "tokenizer.json").write_text('{"type":"byte-v1"}', encoding="utf-8")
    (model_dir / "checkpoint.pt").write_bytes(("checkpoint-" + name).encode("utf-8"))
    return model_dir


class SelectCheckpointTests(unittest.TestCase):
    def test_selects_one_lowest_loss_checkpoint_and_audits_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "candidates"
            root.mkdir()
            make_candidate(root, "candidate-a", 1.8)
            make_candidate(root, "candidate-b", 1.2)
            output = Path(temp) / "selected"
            report_path = Path(temp) / "report.json"
            with patch("own_model.select_phase6_checkpoint.audit_model_dir", return_value={"status": "passed", "errors": []}):
                report = select_checkpoint(root, output, report_path)
            self.assertEqual(report["candidate_count"], 2)
            self.assertEqual(report["selected"]["source_directory"], "candidate-b")
            self.assertEqual(sorted(p.name for p in output.iterdir()), ["checkpoint.pt", "model-manifest.json", "tokenizer.json"])
            self.assertEqual(json.loads(report_path.read_text(encoding="utf-8"))["status"], "selected_one_canonical_checkpoint")

    def test_rejects_candidates_from_different_validation_splits(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "candidates"
            root.mkdir()
            make_candidate(root, "candidate-a", 1.8)
            make_candidate(root, "candidate-b", 1.2, validation_sha="other-validation")
            with patch("own_model.select_phase6_checkpoint.audit_model_dir", return_value={"status": "passed", "errors": []}):
                with self.assertRaisesRegex(ValueError, "not comparable"):
                    select_checkpoint(root, Path(temp) / "selected", Path(temp) / "report.json")

    def test_rejects_missing_validation_metric(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "candidates"
            root.mkdir()
            model_dir = make_candidate(root, "candidate-a", 1.8)
            manifest = json.loads((model_dir / "model-manifest.json").read_text(encoding="utf-8"))
            manifest["validation"] = {}
            (model_dir / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with patch("own_model.select_phase6_checkpoint.audit_model_dir", return_value={"status": "passed", "errors": []}):
                with self.assertRaisesRegex(ValueError, "cross-entropy"):
                    select_checkpoint(root, Path(temp) / "selected", Path(temp) / "report.json")


if __name__ == "__main__":
    unittest.main()
