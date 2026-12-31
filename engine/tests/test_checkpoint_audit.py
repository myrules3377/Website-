import json
import tempfile
import unittest
from pathlib import Path

import torch

from own_model.audit_checkpoint import audit_model_dir, tokenizer_fingerprint, sha256_file
from own_model.model import SmallCausalLM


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
        model = SmallCausalLM(
            vocab_size=8,
            context_length=16,
            width=4,
            layers=1,
            heads=2,
            dropout=0.0,
            position_encoding="rope",
            kv_heads=1,
            normalization="rms_norm",
            feed_forward_type="swiglu",
        )
        config = model.config
        (model_dir / "tokenizer.json").write_text(json.dumps(tokenizer), encoding="utf-8")
        tokenizer_hash = tokenizer_fingerprint(tokenizer)
        checkpoint = {
            "config": config,
            "tokenizer_sha256": tokenizer_hash,
            "training_data_sha256": "a" * 64,
            "step": 12,
            "model_state": model.state_dict(),
        }
        torch.save(checkpoint, model_dir / "checkpoint.pt")
        manifest = {
            "model_name": "Audit fixture",
            "architecture": config.get("architecture"),
            "model_config": config,
            "tokenizer": tokenizer,
            "tokenizer_sha256": tokenizer_hash,
            "training_origin": "random_initialization",
            "training_data": {"sha256": "a" * 64},
            "checkpoint": {
                "file": "checkpoint.pt",
                "sha256": sha256_file(model_dir / "checkpoint.pt"),
            },
        }
        (model_dir / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return model_dir

    def test_valid_bundle_passes_safe_integrity_and_architecture_audit(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = audit_model_dir(self.make_bundle(Path(temporary)))
        self.assertEqual(report["status"], "passed")
        self.assertTrue(report["checks"]["model_architecture_matches_config"])
        self.assertTrue(report["checks"]["strict_state_dict_load_passed"])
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
