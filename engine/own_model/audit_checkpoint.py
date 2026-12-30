"""Integrity and architecture audit for an MY OWN PyTorch checkpoint bundle.

This validates files and tensor metadata only. It does not measure model quality
or prove that inference works on a target device.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def tokenizer_fingerprint(tokenizer: dict[str, Any]) -> str:
    payload = json.dumps(tokenizer, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def audit_model_dir(model_dir: Path) -> dict[str, Any]:
    import torch

    manifest_path = model_dir / "model-manifest.json"
    tokenizer_path = model_dir / "tokenizer.json"
    checkpoint_path = model_dir / "checkpoint.pt"
    checks: dict[str, bool] = {}
    errors: list[str] = []

    for path in (manifest_path, tokenizer_path, checkpoint_path):
        if not path.is_file() or path.is_symlink():
            errors.append(f"Required regular file is missing or unsafe: {path.name}")
    if errors:
        return {"status": "failed", "checks": checks, "errors": errors}

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        tokenizer = json.loads(tokenizer_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"status": "failed", "checks": checks, "errors": [f"Invalid JSON metadata: {exc}"]}

    config = manifest.get("model_config")
    if not isinstance(config, dict):
        return {"status": "failed", "checks": checks, "errors": ["Manifest model_config is missing or invalid."]}

    actual_checkpoint_hash = sha256_file(checkpoint_path)
    expected_checkpoint_hash = manifest.get("checkpoint", {}).get("sha256")
    checks["checkpoint_sha256_matches_manifest"] = actual_checkpoint_hash == expected_checkpoint_hash
    if not checks["checkpoint_sha256_matches_manifest"]:
        errors.append("Checkpoint SHA-256 does not match model-manifest.json.")

    actual_tokenizer_hash = tokenizer_fingerprint(tokenizer)
    expected_tokenizer_hash = manifest.get("tokenizer_sha256")
    checks["tokenizer_sha256_matches_manifest"] = actual_tokenizer_hash == expected_tokenizer_hash
    if not checks["tokenizer_sha256_matches_manifest"]:
        errors.append("Tokenizer fingerprint does not match model-manifest.json.")

    checks["tokenizer_vocab_matches_config"] = tokenizer.get("vocab_size") == config.get("vocab_size")
    if not checks["tokenizer_vocab_matches_config"]:
        errors.append("Tokenizer vocabulary size does not match model configuration.")
    checks["tokenizer_type_supported"] = tokenizer.get("type") in {"byte-v1", "byte-bpe-v1"}
    if not checks["tokenizer_type_supported"]:
        errors.append("Tokenizer type is not supported by this project audit.")
    checks["special_token_ids_valid"] = all(
        isinstance(tokenizer.get(key), int) and 0 <= tokenizer[key] < int(tokenizer.get("vocab_size", 0))
        for key in ("pad_id", "bos_id", "eos_id")
    )
    if not checks["special_token_ids_valid"]:
        errors.append("Tokenizer special token IDs are missing or outside the vocabulary.")

    try:
        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    except Exception as exc:
        return {
            "status": "failed",
            "checks": checks,
            "errors": errors + [f"Safe PyTorch checkpoint load failed: {type(exc).__name__}: {exc}"],
        }

    saved_config = checkpoint.get("config") if isinstance(checkpoint, dict) else None
    checks["checkpoint_config_matches_manifest"] = saved_config == config
    if not checks["checkpoint_config_matches_manifest"]:
        errors.append("Checkpoint architecture config does not match manifest.")

    checks["checkpoint_tokenizer_hash_matches_manifest"] = checkpoint.get("tokenizer_sha256") == expected_tokenizer_hash
    if not checks["checkpoint_tokenizer_hash_matches_manifest"]:
        errors.append("Checkpoint tokenizer fingerprint does not match manifest.")

    training_data = manifest.get("training_data", {})
    checks["checkpoint_training_data_hash_matches_manifest"] = (
        checkpoint.get("training_data_sha256") == training_data.get("sha256")
    )
    if not checks["checkpoint_training_data_hash_matches_manifest"]:
        errors.append("Checkpoint training-data fingerprint does not match manifest.")

    state = checkpoint.get("model_state") if isinstance(checkpoint, dict) else None
    checks["model_state_present"] = isinstance(state, dict) and bool(state)
    if not checks["model_state_present"]:
        errors.append("Checkpoint model_state is missing or empty.")
        state = {}

    tensors = [value for value in state.values() if torch.is_tensor(value)]
    checks["all_state_values_are_tensors"] = len(tensors) == len(state)
    if not checks["all_state_values_are_tensors"]:
        errors.append("Model state contains non-tensor values.")
    finite = all(
        bool(torch.isfinite(tensor).all().item())
        for tensor in tensors
        if tensor.is_floating_point() or tensor.is_complex()
    )
    checks["all_floating_weights_finite"] = finite
    if not finite:
        errors.append("One or more floating-point model weights contain NaN or infinity.")

    vocab = config.get("vocab_size")
    width = config.get("width")
    heads = config.get("heads")
    kv_heads = config.get("kv_heads", heads)
    context = config.get("context_length")
    architecture = config.get("architecture")
    dimensions_valid = (
        all(isinstance(value, int) and value > 0 for value in (vocab, width, heads, kv_heads, context))
        and width % heads == 0
        and heads % kv_heads == 0
    )
    checks["architecture_dimensions_valid"] = dimensions_valid
    if not dimensions_valid:
        errors.append("Model dimensions are invalid or attention head divisibility constraints fail.")

    embedding = state.get("token_embedding.weight")
    checks["embedding_shape_matches_config"] = (
        torch.is_tensor(embedding) and list(embedding.shape) == [vocab, width]
    )
    if not checks["embedding_shape_matches_config"]:
        errors.append("Token embedding shape does not match configured vocabulary and width.")

    model = None
    try:
        from .model import SmallCausalLM

        model = SmallCausalLM(
            vocab_size=vocab,
            context_length=context,
            width=width,
            layers=config.get("layers"),
            heads=heads,
            dropout=config.get("dropout", 0.0),
            position_encoding=config.get("position_encoding"),
            kv_heads=kv_heads,
            normalization=config.get("normalization"),
            feed_forward_type=config.get("feed_forward_type"),
        )
        checks["model_architecture_matches_config"] = model.config == config
        if not checks["model_architecture_matches_config"]:
            errors.append("Reconstructed model architecture does not exactly match the manifest config.")
        model.load_state_dict(state, strict=True)
        checks["strict_state_dict_load_passed"] = True
    except Exception as exc:
        checks["strict_state_dict_load_passed"] = False
        errors.append(f"Strict model architecture/state-dict validation failed: {type(exc).__name__}: {exc}")

    step = checkpoint.get("step")
    checks["training_step_valid"] = isinstance(step, int) and step > 0
    if not checks["training_step_valid"]:
        errors.append("Checkpoint training step is missing or invalid.")

    # state_dict stores the tied token embedding twice (token_embedding + lm_head).
    # Count unique trainable model parameters from the reconstructed module.
    parameter_count = model.parameter_count() if model is not None else sum(int(tensor.numel()) for tensor in tensors)
    return {
        "status": "passed" if not errors else "failed",
        "model_name": manifest.get("model_name"),
        "architecture": architecture,
        "model_config": config,
        "training_step": step,
        "parameter_count": parameter_count,
        "tensor_count": len(tensors),
        "checkpoint_bytes": checkpoint_path.stat().st_size,
        "checkpoint_sha256": actual_checkpoint_hash,
        "tokenizer_sha256": actual_tokenizer_hash,
        "tokenizer_type": tokenizer.get("type"),
        "tokenizer_vocab_size": tokenizer.get("vocab_size"),
        "training_origin": manifest.get("training_origin"),
        "checks": checks,
        "errors": errors,
        "scope_note": (
            "Integrity and architecture metadata audit only; not an inference, "
            "coding-quality, or device-performance certification."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit an MY OWN model checkpoint bundle safely.")
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = audit_model_dir(args.model_dir)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if report.get("status") == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
