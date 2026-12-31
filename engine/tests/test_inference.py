import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import torch

from own_model.inference import generate_text, load_owned_model
from own_model.inference_cli import run
from own_model.model import SmallCausalLM
from own_model.tokenizer import ByteBPETokenizer


class OwnModelInferenceTests(unittest.TestCase):
    def make_bundle(self, root: Path) -> Path:
        folder = root / "model"
        folder.mkdir()
        tokenizer = ByteBPETokenizer(merges=[])
        tokenizer_data = tokenizer.to_dict()
        tokenizer_hash = hashlib.sha256(
            json.dumps(tokenizer_data, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()
        model = SmallCausalLM(
            vocab_size=tokenizer.vocab_size, context_length=16, width=8,
            layers=1, heads=2, dropout=0.0, position_encoding="rope",
            kv_heads=1, normalization="rms_norm", feed_forward_type="swiglu",
        )
        checkpoint_path = folder / "checkpoint.pt"
        torch.save({
            "model_state": model.state_dict(),
            "config": model.config,
            "step": 5,
            "training_data_sha256": "a" * 64,
            "tokenizer_sha256": tokenizer_hash,
        }, checkpoint_path)
        digest = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest()
        manifest = {
            "format_version": 2, "model_name": "Inference test fixture",
            "architecture": model.config["architecture"],
            "model_config": model.config, "tokenizer": tokenizer_data,
            "tokenizer_sha256": tokenizer_hash, "training_origin": "random_initialization",
            "training_data": {"sha256": "a" * 64},
            "checkpoint": {"file": "checkpoint.pt", "sha256": digest},
        }
        (folder / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (folder / "tokenizer.json").write_text(json.dumps(tokenizer_data), encoding="utf-8")
        return folder

    def test_load_and_greedy_generation_are_repeatable(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.make_bundle(Path(tmp))
            model, tokenizer, manifest = load_owned_model(folder)
            self.assertEqual(manifest["training_origin"], "random_initialization")
            first = generate_text(model, tokenizer, "print(1 + 1)", max_new_tokens=6, do_sample=False)
            second = generate_text(model, tokenizer, "print(1 + 1)", max_new_tokens=6, do_sample=False)
            self.assertEqual(first, second)
            self.assertTrue(first.startswith("print(1 + 1)"))

    def test_cli_smoke_reports_audited_model_and_bounded_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run(self.make_bundle(Path(tmp)), "hello", max_new_tokens=5)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["checkpoint_audit"], "passed")
        self.assertLessEqual(result["generated_tokens"], 5)
        self.assertEqual(result["training_origin"], "random_initialization")

    def test_symlinked_model_directory_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = self.make_bundle(base)
            link = base / "model-link"
            link.symlink_to(folder, target_is_directory=True)
            with self.assertRaises(ValueError):
                load_owned_model(link)

    def test_legacy_manifest_uses_checkpoint_config_and_embedded_tokenizer(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.make_bundle(Path(tmp))
            manifest_path = folder / "model-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest.pop("model_config")
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            (folder / "tokenizer.json").unlink()
            model, tokenizer, loaded_manifest = load_owned_model(folder)
            self.assertEqual(model.config["architecture"], loaded_manifest["architecture"])
            self.assertEqual(tokenizer.vocab_size, model.config["vocab_size"])

    def test_malformed_manifest_object_is_rejected_clearly(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.make_bundle(Path(tmp))
            (folder / "model-manifest.json").write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "JSON object"):
                load_owned_model(folder)

    def test_manifest_cannot_select_arbitrary_checkpoint_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.make_bundle(Path(tmp))
            manifest_path = folder / "model-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["checkpoint"]["file"] = "../checkpoint.pt"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "fixed checkpoint"):
                load_owned_model(folder)

    def test_checkpoint_symlink_is_rejected_before_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.make_bundle(Path(tmp))
            checkpoint = folder / "checkpoint.pt"
            target = folder / "real-checkpoint.pt"
            checkpoint.replace(target)
            checkpoint.symlink_to(target.name)
            with self.assertRaisesRegex(ValueError, "symbolic link"):
                load_owned_model(folder)

    def test_inference_rejects_boolean_checkpoint_dimensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.make_bundle(Path(tmp))
            checkpoint_path = folder / "checkpoint.pt"
            checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
            checkpoint["config"]["heads"] = True
            checkpoint["config"]["kv_heads"] = True
            torch.save(checkpoint, checkpoint_path)
            manifest_path = folder / "model-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["model_config"] = checkpoint["config"]
            manifest["checkpoint"]["sha256"] = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "heads must be a positive integer"):
                load_owned_model(folder)

    def test_inference_rejects_non_finite_checkpoint_weights(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.make_bundle(Path(tmp))
            checkpoint_path = folder / "checkpoint.pt"
            checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
            checkpoint["model_state"]["token_embedding.weight"][0, 0] = float("nan")
            torch.save(checkpoint, checkpoint_path)
            manifest_path = folder / "model-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["checkpoint"]["sha256"] = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest()
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "NaN or infinite"):
                load_owned_model(folder)

    def test_manifest_tokenizer_must_match_tokenizer_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.make_bundle(Path(tmp))
            tokenizer_path = folder / "tokenizer.json"
            tokenizer = json.loads(tokenizer_path.read_text(encoding="utf-8"))
            tokenizer["eos_id"] = 99
            tokenizer_path.write_text(json.dumps(tokenizer), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "does not match tokenizer.json"):
                load_owned_model(folder)

    def test_checkpoint_tampering_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.make_bundle(Path(tmp))
            with (folder / "checkpoint.pt").open("ab") as handle:
                handle.write(b"tamper")
            with self.assertRaises(ValueError):
                load_owned_model(folder)


if __name__ == "__main__":
    unittest.main()
