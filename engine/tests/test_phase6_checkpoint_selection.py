"""Unit tests for single-checkpoint selection and sequential lineage."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from own_model.select_phase6_checkpoint import select_checkpoint


def make_candidate(
    root: Path,
    name: str,
    loss: float,
    *,
    validation_sha: str = "val-sha",
    steps: int = 20000,
    resumed_from_step: int = 0,
    resumed_from_checkpoint_sha256: str | None = None,
    rng_state_restored: bool = False,
) -> Path:
    model_dir = root / name
    model_dir.mkdir(parents=True)
    checkpoint = model_dir / "checkpoint.pt"
    checkpoint.write_bytes(("checkpoint-" + name).encode("utf-8"))
    manifest = {
        "model_config": {"architecture": "test-transformer", "width": 8},
        "tokenizer_sha256": "token-sha",
        "training_data": {"sha256": "train-sha"},
        "validation_data": {"sha256": validation_sha},
        "validation": {"average_completion_cross_entropy": loss},
        "training": {
            "total_steps": steps,
            "resumed_from_step": resumed_from_step,
            "resumed_from_checkpoint_sha256": resumed_from_checkpoint_sha256,
            "rng_state_restored": rng_state_restored,
        },
        "architecture": "test-transformer",
        "checkpoint": {"sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest()},
    }
    (model_dir / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (model_dir / "tokenizer.json").write_text('{"type":"byte-v1"}', encoding="utf-8")
    return model_dir


def make_sequential_pair(root: Path, *, second_validation_sha: str = "val-sha") -> tuple[Path, Path]:
    first = make_candidate(root, "candidate-a", 1.8)
    first_hash = hashlib.sha256((first / "checkpoint.pt").read_bytes()).hexdigest()
    second = make_candidate(
        root,
        "candidate-b",
        1.2,
        validation_sha=second_validation_sha,
        steps=40000,
        resumed_from_step=20000,
        resumed_from_checkpoint_sha256=first_hash,
        rng_state_restored=True,
    )
    return first, second


class SelectCheckpointTests(unittest.TestCase):
    def test_selects_one_lowest_loss_checkpoint_and_audits_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "candidates"
            root.mkdir()
            make_sequential_pair(root)
            output = Path(temp) / "selected"
            report_path = Path(temp) / "report.json"
            with patch("own_model.select_phase6_checkpoint.audit_model_dir", return_value={"status": "passed", "errors": []}):
                report = select_checkpoint(root, output, report_path)
            self.assertEqual(report["candidate_count"], 2)
            self.assertEqual(report["selected"]["source_directory"], "candidate-b")
            self.assertEqual(report["lineage"]["status"], "verified_sequential_single_model")
            self.assertEqual(sorted(p.name for p in output.iterdir()), ["checkpoint.pt", "model-manifest.json", "tokenizer.json"])
            self.assertEqual(json.loads(report_path.read_text(encoding="utf-8"))["status"], "selected_one_canonical_checkpoint")

    def test_rejects_candidates_from_different_validation_splits(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "candidates"
            root.mkdir()
            make_sequential_pair(root, second_validation_sha="other-validation")
            with patch("own_model.select_phase6_checkpoint.audit_model_dir", return_value={"status": "passed", "errors": []}):
                with self.assertRaisesRegex(ValueError, "not comparable"):
                    select_checkpoint(root, Path(temp) / "selected", Path(temp) / "report.json")

    def test_rejects_missing_validation_metric(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "candidates"
            root.mkdir()
            first, _ = make_sequential_pair(root)
            manifest = json.loads((first / "model-manifest.json").read_text(encoding="utf-8"))
            manifest["validation"] = {}
            (first / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with patch("own_model.select_phase6_checkpoint.audit_model_dir", return_value={"status": "passed", "errors": []}):
                with self.assertRaisesRegex(ValueError, "cross-entropy"):
                    select_checkpoint(root, Path(temp) / "selected", Path(temp) / "report.json")

    def test_rejects_independent_second_model_without_parent_checkpoint_lineage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "candidates"
            root.mkdir()
            make_sequential_pair(root)
            second_manifest_path = root / "candidate-b" / "model-manifest.json"
            manifest = json.loads(second_manifest_path.read_text(encoding="utf-8"))
            manifest["training"]["resumed_from_checkpoint_sha256"] = "0" * 64
            second_manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with patch("own_model.select_phase6_checkpoint.audit_model_dir", return_value={"status": "passed", "errors": []}):
                with self.assertRaisesRegex(ValueError, "parent hash"):
                    select_checkpoint(root, Path(temp) / "selected", Path(temp) / "report.json")


if __name__ == "__main__":
    unittest.main()
