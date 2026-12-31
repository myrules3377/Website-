"""Integrity and architecture audit for an MY OWN PyTorch checkpoint bundle.

This validates files and tensor metadata only. It does not measure model quality
or prove that inference works on a target device.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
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


def audit_model_dir(model_dir: Path, *, require_training_lineage: bool = False) -> dict[str, Any]:
    import torch

    requested_dir = Path(model_dir)
    if requested_dir.is_symlink() or not requested_dir.is_dir():
        return {
            "status": "failed", "checks": {},
            "errors": ["Model directory must be a regular directory and must not be a symbolic link."],
        }
    model_dir = requested_dir.resolve()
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
    if not isinstance(manifest, dict) or not isinstance(tokenizer, dict):
        return {
            "status": "failed", "checks": checks,
            "errors": ["Manifest and tokenizer metadata must both be JSON objects."],
        }

    config = manifest.get("model_config")
    if not isinstance(config, dict):
        return {"status": "failed", "checks": checks, "errors": ["Manifest model_config is missing or invalid."]}
    checkpoint_meta = manifest.get("checkpoint")
    if not isinstance(checkpoint_meta, dict):
        return {"status": "failed", "checks": checks, "errors": ["Manifest checkpoint metadata is missing or invalid."]}
    training_meta = manifest.get("training")
    training_metadata_available = isinstance(training_meta, dict)
    if not training_metadata_available:
        if require_training_lineage:
            return {"status": "failed", "checks": checks, "errors": ["Manifest training metadata is missing or invalid."]}
        training_meta = {}
    training_data = manifest.get("training_data")
    validation_data = manifest.get("validation_data")
    if not isinstance(training_data, dict):
        if require_training_lineage:
            return {
                "status": "failed", "checks": checks,
                "errors": ["Manifest training_data metadata must be an object."],
            }
        training_data = None
    if not isinstance(validation_data, dict):
        if require_training_lineage:
            return {
                "status": "failed", "checks": checks,
                "errors": ["Manifest validation_data metadata must be an object."],
            }
        validation_data = None

    expected_checkpoint_hash = checkpoint_meta.get("sha256")
    checks["checkpoint_filename_matches_manifest"] = checkpoint_meta.get("file") == checkpoint_path.name
    if not checks["checkpoint_filename_matches_manifest"]:
        errors.append("Manifest checkpoint filename does not match the audited checkpoint file.")
    checks["checkpoint_sha256_format_valid"] = (
        isinstance(expected_checkpoint_hash, str) and re.fullmatch(r"[0-9a-f]{64}", expected_checkpoint_hash) is not None
    )
    if not checks["checkpoint_sha256_format_valid"]:
        errors.append("Manifest checkpoint SHA-256 must be a 64-character lowercase hexadecimal digest.")

    actual_checkpoint_hash = sha256_file(checkpoint_path)
    checks["checkpoint_sha256_matches_manifest"] = actual_checkpoint_hash == expected_checkpoint_hash
    if not checks["checkpoint_sha256_matches_manifest"]:
        errors.append("Checkpoint SHA-256 does not match model-manifest.json.")

    actual_tokenizer_hash = tokenizer_fingerprint(tokenizer)
    expected_tokenizer_hash = manifest.get("tokenizer_sha256")
    checks["manifest_tokenizer_matches_tokenizer_file"] = manifest.get("tokenizer") == tokenizer
    if not checks["manifest_tokenizer_matches_tokenizer_file"]:
        errors.append("Embedded manifest tokenizer does not match tokenizer.json.")
    checks["tokenizer_sha256_matches_manifest"] = actual_tokenizer_hash == expected_tokenizer_hash
    if not checks["tokenizer_sha256_matches_manifest"]:
        errors.append("Tokenizer fingerprint does not match model-manifest.json.")

    tokenizer_vocab = tokenizer.get("vocab_size")
    checks["tokenizer_vocab_is_valid_integer"] = (
        isinstance(tokenizer_vocab, int) and not isinstance(tokenizer_vocab, bool) and tokenizer_vocab > 0
    )
    if not checks["tokenizer_vocab_is_valid_integer"]:
        errors.append("Tokenizer vocabulary size must be a positive integer.")
    checks["tokenizer_vocab_matches_config"] = (
        checks["tokenizer_vocab_is_valid_integer"] and tokenizer_vocab == config.get("vocab_size")
    )
    if not checks["tokenizer_vocab_matches_config"]:
        errors.append("Tokenizer vocabulary size does not match model configuration.")
    tokenizer_type = tokenizer.get("type")
    checks["tokenizer_type_supported"] = tokenizer_type in {"utf8-byte-v1", "byte-bpe-v1"}
    if not checks["tokenizer_type_supported"]:
        errors.append("Tokenizer type is not supported by the inference runtime.")
    tokenizer_structure_valid = False
    try:
        from .tokenizer import ByteBPETokenizer, ByteTokenizer

        if tokenizer_type == "utf8-byte-v1":
            ByteTokenizer(
                pad_id=tokenizer.get("pad_id", 256),
                bos_id=tokenizer.get("bos_id", 257),
                eos_id=tokenizer.get("eos_id", 258),
                vocab_size=tokenizer.get("vocab_size", 259),
            )
            tokenizer_structure_valid = True
        elif tokenizer_type == "byte-bpe-v1":
            ByteBPETokenizer.from_dict(tokenizer)
            tokenizer_structure_valid = True
    except (TypeError, ValueError, KeyError) as exc:
        errors.append(f"Tokenizer structure is invalid: {type(exc).__name__}: {exc}")
    checks["tokenizer_structure_valid"] = tokenizer_structure_valid
    if not tokenizer_structure_valid and checks["tokenizer_type_supported"]:
        errors.append("Tokenizer merge table or special-token configuration is invalid.")
    checks["special_token_ids_valid"] = (
        checks["tokenizer_vocab_is_valid_integer"]
        and all(
            isinstance(tokenizer.get(key), int)
            and not isinstance(tokenizer.get(key), bool)
            and 0 <= tokenizer[key] < tokenizer_vocab
            for key in ("pad_id", "bos_id", "eos_id")
        )
        and len({tokenizer.get(key) for key in ("pad_id", "bos_id", "eos_id")}) == 3
    )
    if not checks["special_token_ids_valid"]:
        errors.append("Tokenizer special token IDs must be three unique integers inside the vocabulary.")

    try:
        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    except Exception as exc:
        return {
            "status": "failed",
            "checks": checks,
            "errors": errors + [f"Safe PyTorch checkpoint load failed: {type(exc).__name__}: {exc}"],
        }
    if not isinstance(checkpoint, dict):
        return {
            "status": "failed", "checks": checks,
            "errors": errors + ["Safe checkpoint payload must be a dictionary."],
        }

    saved_config = checkpoint.get("config")
    checks["checkpoint_config_matches_manifest"] = saved_config == config
    if not checks["checkpoint_config_matches_manifest"]:
        errors.append("Checkpoint architecture config does not match manifest.")

    checks["checkpoint_tokenizer_hash_matches_manifest"] = checkpoint.get("tokenizer_sha256") == expected_tokenizer_hash
    if not checks["checkpoint_tokenizer_hash_matches_manifest"]:
        errors.append("Checkpoint tokenizer fingerprint does not match manifest.")

    if isinstance(training_data, dict):
        checks["checkpoint_training_data_hash_matches_manifest"] = (
            checkpoint.get("training_data_sha256") == training_data.get("sha256")
        )
        if not checks["checkpoint_training_data_hash_matches_manifest"]:
            errors.append("Checkpoint training-data fingerprint does not match manifest.")
    else:
        checks["checkpoint_training_data_hash_matches_manifest"] = not require_training_lineage

    training_step = checkpoint.get("step")
    checks["training_step_valid"] = (
        isinstance(training_step, int) and not isinstance(training_step, bool) and training_step > 0
    )
    if not checks["training_step_valid"]:
        errors.append("Checkpoint training step is missing or invalid.")

    checks["training_metadata_present"] = training_metadata_available
    manifest_total_steps = training_meta.get("total_steps")
    manifest_steps = training_meta.get("steps")
    resumed_from_step = training_meta.get("resumed_from_step")
    steps_this_run = training_meta.get("steps_this_run")
    if training_metadata_available:
        checks["manifest_training_step_matches_checkpoint"] = (
            isinstance(training_step, int) and not isinstance(training_step, bool)
            and isinstance(manifest_total_steps, int) and not isinstance(manifest_total_steps, bool)
            and isinstance(manifest_steps, int) and not isinstance(manifest_steps, bool)
            and manifest_total_steps == training_step and manifest_steps == training_step
        )
        if not checks["manifest_training_step_matches_checkpoint"]:
            errors.append("Manifest steps/total_steps do not match the checkpoint optimizer step.")
    else:
        checks["manifest_training_step_matches_checkpoint"] = not require_training_lineage

    if require_training_lineage:
        checks["training_segment_metadata_valid"] = (
            isinstance(resumed_from_step, int) and not isinstance(resumed_from_step, bool)
            and resumed_from_step >= 0
            and isinstance(steps_this_run, int) and not isinstance(steps_this_run, bool)
            and steps_this_run > 0
            and resumed_from_step + steps_this_run == training_step
            and training_meta.get("objective") == "completion-only-supervised-finetuning-with-full-text-fallback"
        )
        if not checks["training_segment_metadata_valid"]:
            errors.append("Training segment metadata does not reconcile with the checkpoint step.")

    checkpoint_parent = checkpoint.get("parent_checkpoint_sha256")
    manifest_parent = training_meta.get("resumed_from_checkpoint_sha256")
    has_parent_metadata = (
        "parent_checkpoint_sha256" in checkpoint
        or "resumed_from_checkpoint_sha256" in training_meta
    )
    checks["checkpoint_parent_matches_manifest"] = (
        checkpoint_parent == manifest_parent
        if has_parent_metadata or require_training_lineage else True
    )
    if not checks["checkpoint_parent_matches_manifest"]:
        errors.append("Checkpoint parent SHA-256 does not match manifest training lineage.")
    if require_training_lineage:
        parent_is_valid = manifest_parent is None or (
            isinstance(manifest_parent, str)
            and re.fullmatch(r"[0-9a-f]{64}", manifest_parent) is not None
        )
        checks["checkpoint_parent_format_valid"] = parent_is_valid
        if not parent_is_valid:
            errors.append("Checkpoint parent SHA-256 must be null or a 64-character lowercase hexadecimal digest.")
        if resumed_from_step == 0 and manifest_parent is not None:
            errors.append("A first training segment cannot claim a parent checkpoint.")
        if isinstance(resumed_from_step, int) and not isinstance(resumed_from_step, bool) and resumed_from_step > 0:
            if manifest_parent is None:
                errors.append("A resumed training segment must identify its parent checkpoint hash.")
            if training_meta.get("rng_state_restored") is not True:
                errors.append("A resumed training segment must confirm RNG-state restoration.")

    optimizer_state = checkpoint.get("optimizer_state")
    checks["optimizer_state_present"] = isinstance(optimizer_state, dict)
    optimizer_structure_valid = (
        isinstance(optimizer_state, dict)
        and isinstance(optimizer_state.get("state"), dict)
        and isinstance(optimizer_state.get("param_groups"), list)
        and bool(optimizer_state.get("param_groups"))
        and all(
            isinstance(group, dict) and isinstance(group.get("params"), list)
            for group in optimizer_state.get("param_groups", [])
        )
    )
    checks["optimizer_state_structure_valid"] = optimizer_structure_valid
    if require_training_lineage and not optimizer_structure_valid:
        errors.append("Phase 6 checkpoint optimizer_state is missing or structurally invalid.")

    rng_state = checkpoint.get("rng_state")
    python_rng = rng_state.get("python") if isinstance(rng_state, dict) else None
    cpu_rng = rng_state.get("torch_cpu") if isinstance(rng_state, dict) else None
    rng_structure_valid = (
        isinstance(cpu_rng, torch.Tensor) and cpu_rng.dtype == torch.uint8 and cpu_rng.ndim == 1
        and isinstance(python_rng, list) and len(python_rng) == 3
        and isinstance(python_rng[0], int) and not isinstance(python_rng[0], bool)
        and isinstance(python_rng[1], list)
        and all(isinstance(value, int) and not isinstance(value, bool) for value in python_rng[1])
        and (python_rng[2] is None or isinstance(python_rng[2], (int, float)))
    )
    checks["rng_state_present"] = rng_structure_valid
    if require_training_lineage and not rng_structure_valid:
        errors.append("Phase 6 checkpoint is missing a valid CPU/Python RNG state.")

    checks["training_origin_is_random_initialization"] = manifest.get("training_origin") == "random_initialization"
    if not checks["training_origin_is_random_initialization"]:
        errors.append("Checkpoint training origin must be random_initialization.")

    checks["manifest_architecture_matches_config"] = manifest.get("architecture") == config.get("architecture")
    if not checks["manifest_architecture_matches_config"]:
        errors.append("Manifest architecture does not match model_config architecture.")

    for label, metadata in (("training_data", training_data), ("validation_data", validation_data)):
        if metadata is None:
            checks[f"{label}_sha256_format_valid"] = not require_training_lineage
            continue
        fingerprint = metadata.get("sha256")
        if not isinstance(fingerprint, str) or re.fullmatch(r"[0-9a-f]{64}", fingerprint) is None:
            checks[f"{label}_sha256_format_valid"] = False
            errors.append(f"Manifest {label} SHA-256 must be a 64-character lowercase hexadecimal digest.")
        else:
            checks[f"{label}_sha256_format_valid"] = True

    state = checkpoint.get("model_state")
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
    layers = config.get("layers")
    heads = config.get("heads")
    kv_heads = config.get("kv_heads", heads)
    context = config.get("context_length")
    dropout = config.get("dropout", 0.0)
    architecture = config.get("architecture")
    dimensions_valid = (
        all(
            isinstance(value, int) and not isinstance(value, bool) and value > 0
            for value in (vocab, width, layers, heads, kv_heads, context)
        )
        and width % heads == 0
        and heads % kv_heads == 0
    )
    checks["architecture_dimensions_valid"] = dimensions_valid
    if not dimensions_valid:
        errors.append("Model dimensions are invalid or attention head divisibility constraints fail.")
    dropout_valid = (
        isinstance(dropout, (int, float)) and not isinstance(dropout, bool)
        and math.isfinite(float(dropout)) and 0.0 <= float(dropout) < 1.0
    )
    checks["dropout_config_valid"] = dropout_valid
    if not dropout_valid:
        errors.append("Model dropout must be a finite numeric value in [0, 1).")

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

    # state_dict stores the tied token embedding twice (token_embedding + lm_head).
    # Count unique trainable model parameters from the reconstructed module.
    parameter_count = model.parameter_count() if model is not None else sum(int(tensor.numel()) for tensor in tensors)
    step = checkpoint.get("step")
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
