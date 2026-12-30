"""Export a verified project-owned checkpoint to a portable browser model ZIP."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import zipfile
from pathlib import Path

import torch

from .audit_checkpoint import audit_model_dir


SUPPORTED_ARCHITECTURE = "small-causal-transformer-v3-rope-gqa-rmsnorm-swiglu"


def export_browser_package(model_dir: Path, output_zip: Path) -> dict:
    model_dir = model_dir.resolve()
    report = audit_model_dir(model_dir)
    if report.get("status") != "passed":
        raise ValueError("Checkpoint audit failed: " + "; ".join(report.get("errors", [])))
    manifest = json.loads((model_dir / "model-manifest.json").read_text(encoding="utf-8"))
    if manifest.get("architecture") != SUPPORTED_ARCHITECTURE:
        raise ValueError("Browser runtime currently supports only " + SUPPORTED_ARCHITECTURE)
    config = manifest.get("model_config")
    if not isinstance(config, dict):
        raise ValueError("Missing model_config in checkpoint manifest")
    if config.get("position_encoding") != "rope" or config.get("normalization") != "rms_norm" or config.get("feed_forward_type") != "swiglu":
        raise ValueError("Unsupported model configuration for browser runtime")
    checkpoint_meta = manifest.get("checkpoint", {})
    checkpoint_path = (model_dir / checkpoint_meta["file"]).resolve()
    if model_dir not in checkpoint_path.parents:
        raise ValueError("Checkpoint path escapes model directory")
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    state = checkpoint.get("model_state")
    if not isinstance(state, dict):
        raise ValueError("Checkpoint has no model_state")
    tensors: dict[str, dict] = {}
    chunks: list[bytes] = []
    offset = 0
    for name, value in state.items():
        if name == "lm_head.weight":
            continue  # tied to token_embedding.weight; represented as an alias below
        if not isinstance(value, torch.Tensor) or not value.is_floating_point():
            raise ValueError(f"Unsupported state entry: {name}")
        tensor = value.detach().to(device="cpu", dtype=torch.float32).contiguous()
        raw = bytes(tensor.untyped_storage())  # CPU float32 storage is already contiguous little-endian on CI targets.
        tensors[name] = {"shape": list(tensor.shape), "offset": offset, "length": len(raw)}
        chunks.append(raw)
        offset += len(raw)
    weights = b"".join(chunks)
    package_manifest = {
        "format": "my-own-vip-browser-model",
        "format_version": 1,
        "model_name": manifest.get("model_name", "MY OWN VIP Model"),
        "architecture": manifest["architecture"],
        "model_config": config,
        "tokenizer": manifest["tokenizer"],
        "training_origin": manifest.get("training_origin"),
        "checkpoint_sha256": checkpoint_meta.get("sha256"),
        "weights_file": "weights.bin",
        "weights_sha256": hashlib.sha256(weights).hexdigest(),
        "weights_bytes": len(weights),
        "tensors": tensors,
        "aliases": {"lm_head.weight": "token_embedding.weight"},
        "parameter_count_unique": int(report.get("parameter_count", 0)),
        "runtime": {"id": "my-own-browser-runtime-v1", "precision": "float32", "device": "cpu"},
        "limits": {"context_length": int(config["context_length"]), "max_new_tokens_per_request": 256},
    }
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        archive.writestr("model-manifest.json", json.dumps(package_manifest, ensure_ascii=False, indent=2))
        archive.writestr("weights.bin", weights)
    return {
        "status": "ok",
        "output": str(output_zip),
        "weights_bytes": len(weights),
        "tensor_count": len(tensors),
        "architecture": manifest["architecture"],
        "checkpoint_sha256": checkpoint_meta.get("sha256"),
        "weights_sha256": package_manifest["weights_sha256"],
        "training_origin": manifest.get("training_origin"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Export an audited own-model checkpoint for offline browser inference.")
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = export_browser_package(args.model_dir, args.output)
    except (ValueError, OSError, KeyError, RuntimeError, zipfile.BadZipFile) as exc:
        parser.exit(2, f"browser export failed: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
