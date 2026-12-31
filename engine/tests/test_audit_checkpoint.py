import hashlib
import json
import random
import tempfile

import torch

from own_model.audit_checkpoint import audit_model_dir
from own_model.model import SmallCausalLM
from own_model.tokenizer import ByteBPETokenizer, ByteTokenizer


def _write_bundle(root, *, include_lineage=True, utf8_byte_tokenizer=False):
    root.mkdir(parents=True, exist_ok=True)
    tokenizer = ByteTokenizer() if utf8_byte_tokenizer else ByteBPETokenizer(merges=[])
    tokenizer_data = tokenizer.to_dict()
    tokenizer_sha = hashlib.sha256(
        json.dumps(tokenizer_data, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    model = SmallCausalLM(
        vocab_size=tokenizer.vocab_size,
        context_length=16,
        width=8,
        layers=1,
        heads=2,
        dropout=0.0,
        position_encoding="rope",
        kv_heads=1,
        normalization="rms_norm",
        feed_forward_type="swiglu",
    )
    checkpoint = {
        "model_state": model.state_dict(),
        "config": model.config,
        "step": 5,
        "training_data_sha256": "a" * 64,
        "tokenizer_sha256": tokenizer_sha,
    }
    training = {
        "objective": "completion-only-supervised-finetuning-with-full-text-fallback",
        "steps": 5,
        "total_steps": 5,
        "steps_this_run": 5,
        "resumed_from_step": 0,
        "resumed_from_checkpoint_sha256": None,
        "rng_state_restored": False,
    }
    training_data = {"sha256": "a" * 64}
    validation_data = {"sha256": "b" * 64}
    if include_lineage:
        optimizer = torch.optim.AdamW(model.parameters())
        python_state = random.getstate()
        checkpoint.update({
            "optimizer_state": optimizer.state_dict(),
            "parent_checkpoint_sha256": None,
            "rng_state": {
                "torch_cpu": torch.get_rng_state(),
                "python": [python_state[0], list(python_state[1]), python_state[2]],
            },
        })
    checkpoint_path = root / "checkpoint.pt"
    torch.save(checkpoint, checkpoint_path)
    manifest = {
        "format_version": 2,
        "model_name": "Audit test model",
        "architecture": model.config["architecture"],
        "model_config": model.config,
        "tokenizer": tokenizer_data,
        "tokenizer_sha256": tokenizer_sha,
        "training_origin": "random_initialization",
        "checkpoint": {
            "file": "checkpoint.pt",
            "sha256": hashlib.sha256(checkpoint_path.read_bytes()).hexdigest(),
        },
    }
    if include_lineage:
        manifest.update({
            "training": training,
            "training_data": training_data,
            "validation_data": validation_data,
            "validation": {"average_completion_cross_entropy": 2.5},
        })
    (root / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (root / "tokenizer.json").write_text(json.dumps(tokenizer_data), encoding="utf-8")
    return root


def test_strict_phase6_checkpoint_audit_accepts_consistent_lineage(tmp_path):
    bundle = _write_bundle(tmp_path / "strict", include_lineage=True)
    report = audit_model_dir(bundle, require_training_lineage=True)
    assert report["status"] == "passed", report["errors"]
    assert report["checks"]["manifest_training_step_matches_checkpoint"] is True
    assert report["checks"]["optimizer_state_structure_valid"] is True
    assert report["checks"]["rng_state_present"] is True


def test_strict_phase6_audit_rejects_manifest_step_mismatch(tmp_path):
    bundle = _write_bundle(tmp_path / "mismatch", include_lineage=True)
    manifest_path = bundle / "model-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["training"]["total_steps"] = 6
    manifest["training"]["steps"] = 6
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = audit_model_dir(bundle, require_training_lineage=True)
    assert report["status"] == "failed"
    assert any("steps/total_steps" in error for error in report["errors"])


def test_checkpoint_audit_rejects_non_object_manifest_without_crashing(tmp_path):
    bundle = _write_bundle(tmp_path / "malformed", include_lineage=False)
    (bundle / "model-manifest.json").write_text("[]", encoding="utf-8")
    report = audit_model_dir(bundle)
    assert report["status"] == "failed"
    assert any("JSON objects" in error for error in report["errors"])


def test_checkpoint_audit_rejects_boolean_layer_count_and_dropout(tmp_path):
    bundle = _write_bundle(tmp_path / "boolean-layer", include_lineage=False)
    manifest_path = bundle / "model-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["model_config"]["layers"] = True
    manifest["model_config"]["dropout"] = False
    checkpoint_path = bundle / "checkpoint.pt"
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    checkpoint["config"]["layers"] = True
    checkpoint["config"]["dropout"] = False
    torch.save(checkpoint, checkpoint_path)
    manifest["checkpoint"]["sha256"] = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = audit_model_dir(bundle)
    assert report["status"] == "failed"
    assert report["checks"]["architecture_dimensions_valid"] is False
    assert report["checks"]["dropout_config_valid"] is False


def test_checkpoint_audit_rejects_boolean_architecture_dimensions(tmp_path):
    bundle = _write_bundle(tmp_path / "boolean-dim", include_lineage=False)
    manifest_path = bundle / "model-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["model_config"]["heads"] = True
    manifest["model_config"]["kv_heads"] = True
    checkpoint_path = bundle / "checkpoint.pt"
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    checkpoint["config"]["heads"] = True
    checkpoint["config"]["kv_heads"] = True
    torch.save(checkpoint, checkpoint_path)
    manifest["checkpoint"]["sha256"] = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = audit_model_dir(bundle)
    assert report["status"] == "failed"
    assert report["checks"]["architecture_dimensions_valid"] is False


def test_checkpoint_audit_rejects_malformed_tokenizer_vocab_without_crashing(tmp_path):
    bundle = _write_bundle(tmp_path / "bad-tokenizer", include_lineage=False)
    tokenizer_path = bundle / "tokenizer.json"
    tokenizer = json.loads(tokenizer_path.read_text(encoding="utf-8"))
    tokenizer["vocab_size"] = "not-an-integer"
    tokenizer_path.write_text(json.dumps(tokenizer), encoding="utf-8")
    manifest_path = bundle / "model-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["tokenizer"] = tokenizer
    manifest["tokenizer_sha256"] = hashlib.sha256(
        json.dumps(tokenizer, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = audit_model_dir(bundle)
    assert report["status"] == "failed"
    assert any("vocabulary size" in error for error in report["errors"])


def test_legacy_inference_bundle_remains_auditable_without_lineage_fields(tmp_path):
    bundle = _write_bundle(tmp_path / "legacy", include_lineage=False)
    report = audit_model_dir(bundle)
    assert report["status"] == "passed", report["errors"]
    strict = audit_model_dir(bundle, require_training_lineage=True)
    assert strict["status"] == "failed"

def test_checkpoint_audit_accepts_runtime_supported_utf8_byte_tokenizer(tmp_path):
    bundle = _write_bundle(
        tmp_path / "utf8-byte",
        include_lineage=False,
        utf8_byte_tokenizer=True,
    )
    report = audit_model_dir(bundle)
    assert report["status"] == "passed", report["errors"]
    assert report["tokenizer_type"] == "utf8-byte-v1"
    assert report["checks"]["tokenizer_structure_valid"] is True


def test_checkpoint_audit_rejects_invalid_bpe_merge_table(tmp_path):
    bundle = _write_bundle(tmp_path / "bad-bpe", include_lineage=False)
    tokenizer_path = bundle / "tokenizer.json"
    tokenizer = json.loads(tokenizer_path.read_text(encoding="utf-8"))
    tokenizer["merges"] = [[999, 1000]]
    tokenizer["vocab_size"] = 260
    tokenizer_path.write_text(json.dumps(tokenizer), encoding="utf-8")
    manifest_path = bundle / "model-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["tokenizer"] = tokenizer
    manifest["tokenizer_sha256"] = hashlib.sha256(
        json.dumps(tokenizer, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = audit_model_dir(bundle)
    assert report["status"] == "failed"
    assert any("Tokenizer structure is invalid" in error for error in report["errors"])

def test_checkpoint_audit_rejects_symlinked_model_directory(tmp_path):
    target = _write_bundle(tmp_path / "target", include_lineage=False)
    link = tmp_path / "model-link"
    link.symlink_to(target, target_is_directory=True)
    report = audit_model_dir(link)
    assert report["status"] == "failed"
    assert any("symbolic link" in error for error in report["errors"])
\n