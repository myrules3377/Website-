import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import torch

from own_model.export_browser import export_browser_package
from own_model.model import SmallCausalLM
from own_model.tokenizer import ByteBPETokenizer


class BrowserExportTests(unittest.TestCase):
    def make_bundle(self, root: Path) -> Path:
        folder = root / "owned-checkpoint"
        folder.mkdir()
        tokenizer = ByteBPETokenizer(merges=[])
        tokenizer_data = tokenizer.to_dict()
        tokenizer_hash = hashlib.sha256(
            json.dumps(tokenizer_data, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()
        model = SmallCausalLM(
            vocab_size=tokenizer.vocab_size, context_length=16, width=8, layers=1,
            heads=2, dropout=0.0, position_encoding="rope", kv_heads=1,
            normalization="rms_norm", feed_forward_type="swiglu",
        )
        checkpoint_path = folder / "checkpoint.pt"
        torch.save({
            "model_state": model.state_dict(), "config": model.config, "step": 5,
            "training_data_sha256": "a" * 64, "tokenizer_sha256": tokenizer_hash,
        }, checkpoint_path)
        checkpoint_hash = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest()
        manifest = {
            "format_version": 2, "model_name": "Export fixture",
            "architecture": model.config["architecture"], "model_config": model.config,
            "tokenizer": tokenizer_data, "tokenizer_sha256": tokenizer_hash,
            "training_origin": "random_initialization", "training_data": {"sha256": "a" * 64},
            "checkpoint": {"file": "checkpoint.pt", "sha256": checkpoint_hash},
        }
        (folder / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (folder / "tokenizer.json").write_text(json.dumps(tokenizer_data), encoding="utf-8")
        return folder

    def test_exports_verified_portable_zip_with_hashes_and_tied_weights(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "browser-model.zip"
            result = export_browser_package(self.make_bundle(root), output)
            self.assertEqual(result["status"], "ok")
            self.assertTrue(output.is_file())
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(set(archive.namelist()), {"model-manifest.json", "weights.bin"})
                manifest = json.loads(archive.read("model-manifest.json"))
                weights = archive.read("weights.bin")
            self.assertEqual(manifest["format"], "my-own-vip-browser-model")
            self.assertEqual(manifest["aliases"]["lm_head.weight"], "token_embedding.weight")
            self.assertEqual(manifest["weights_sha256"], hashlib.sha256(weights).hexdigest())
            self.assertNotIn("lm_head.weight", manifest["tensors"])
            self.assertEqual(manifest["training_origin"], "random_initialization")
            self.assertEqual(manifest["limits"]["max_new_tokens_per_request"], 256)

    def test_refuses_non_v3_architecture(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.make_bundle(Path(tmp))
            manifest_path = folder / "model-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["architecture"] = "unknown"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(ValueError):
                export_browser_package(folder, Path(tmp) / "rejected.zip")


if __name__ == "__main__":
    unittest.main()
