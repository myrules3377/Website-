import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import torch

from own_model.audit_checkpoint import audit_model_dir, tokenizer_fingerprint, sha256_file


class CheckpointAuditTests(unittest.TestCase):
    def make_bundle(self, folder: Path) -> Path:
        model_dir = folder / "model"
        model_dir.mkdir()
        tokenizer = {
            "type": "byte-bpe-v1",
            "pad_id": 0,
            "bos_id": 1,
            "eos_id": 2,
            "vocab_size": 8,
            "merges": [],
        }
        config = {
            "architecture": "test-decoder",
            "vocab_size": 8,
            "context_length": 16,
            "width": 4,
            "layers": 1,
            "heads": 2,
            "kv_heads": 1,
        }
        (model_dir / "tokenizer.json").write_text(json.dumps(tokenizer), encoding="utf-8")
        tokenizer_hash = tokenizer_fingerprint(tokenizer)
        checkpoint = {
            "config": config,
            "tokenizer_sha256": tokenizer_hash,
            "training_data_sha256": "a" * 64,
            "step": 12,
            "model_state": {
                "token_embedding.weight": torch.zeros(8, 4),
                "projection.weight": torch.ones(4, 4),
            },
        }
        torch.save(checkpoint, model_dir / "checkpoint.pt")
        manifest = {
            "model_name": "Audit fixture",
            "model_config": config,
            "tokenizer_sha256": tokenizer_hash,
            "training_origin": "random_initialization",
            "training_data": {"sha256": "a" * 64},
            "checkpoint": {"sha256": sha256_file(model_dir / "checkpoint.pt")},
        }
        (model_dir / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return model_dir

    def test_valid_bundle_passes_safe_integrity_audit(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = audit_model_dir(self.make_bundle(Path(temporary)))
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["parameter_count"], 48)
        self.assertTrue(all(report["checks"].values()))

    def test_modified_checkpoint_fails_hash_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            model_dir = self.make_bundle(Path(temporary))
            with (model_dir / "checkpoint.pt").open("ab") as handle:
                handle.write(b"tamper")
            report = audit_model_dir(model_dir)
        self.assertEqual(report["status"], "failed")
        self.assertFalse(report["checks"]["checkpoint_sha256_matches_manifest"])


if __name__ == "__main__":
    unittest.main()
