import json
import random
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
        python_rng = random.getstate()
        checkpoint = {
            "config": config,
            "tokenizer_sha256": tokenizer_hash,
            "training_data_sha256": "a" * 64,
            "step": 12,
            "model_state": model.state_dict(),
            "optimizer_state": {"state": {}, "param_groups": [{"params": []}]},
            "rng_state": {"python": [3, [1, 2, 3], None], "torch_cpu": torch.get_rng_state()},
            "optimizer_state": torch.optim.Adam(model.parameters()).state_dict(),
            "rng_state": {
                "python": [python_rng[0], list(python_rng[1]), python_rng[2]],
                "torch_cpu": torch.get_rng_state(),
            },
        }
        torch.save(checkpoint, model_dir / "checkpoint.pt")
        manifest = {
            "model_name": "Audit fixture",
            "architecture": config.get("architecture"),
            "model_config": config,
            "tokenizer": tokenizer,
            "tokenizer_sha256": tokenizer_hash,
            "training_origin": "random_initialization",
            "training": {"total_steps": 12, "steps": 12, "resumed_from_step": 0, "steps_this_run": 12,
                         "objective": "completion-only-supervised-finetuning-with-full-text-fallback"},
            "validation_data": {"sha256": "b" * 64},
            "training": {
                "steps": 12,
                "total_steps": 12,
                "resumed_from_step": 0,
                "steps_this_run": 12,
                "objective": "completion-only-supervised-finetuning-with-full-text-fallback",
            },
            "training_data": {"sha256": "a" * 64},
            "validation_data": {"sha256": "b" * 64},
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
        self.assertEqual(report["status"], "passed", report["errors"])
        self.assertTrue(report["checks"]["model_architecture_matches_config"])
        self.assertTrue(report["checks"]["strict_state_dict_load_passed"])
        self.assertTrue(all(report["checks"].values()), report["checks"])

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
