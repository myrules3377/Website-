"""Select one canonical Phase 6 checkpoint from comparable training candidates.

Candidates must share architecture, tokenizer, training-data fingerprint, and
validation-data fingerprint. Selection uses held-out completion cross-entropy.
The output directory contains exactly one audited checkpoint bundle.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from pathlib import Path
from typing import Any

from .audit_checkpoint import audit_model_dir


BUNDLE_FILES = ("checkpoint.pt", "tokenizer.json", "model-manifest.json")


def _read_manifest(model_dir: Path) -> dict[str, Any]:
    path = model_dir / "model-manifest.json"
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Unsafe or missing manifest: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Manifest must be a JSON object: {path}")
    return value


def _comparable_signature(manifest: dict[str, Any]) -> tuple[str, str, str, str]:
    config = manifest.get("model_config")
    training = manifest.get("training_data")
    validation = manifest.get("validation_data")
    if not isinstance(config, dict) or not isinstance(training, dict) or not isinstance(validation, dict):
        raise ValueError("Candidate is missing model_config, training_data, or validation_data metadata.")
    fingerprints = (
        str(manifest.get("tokenizer_sha256", "")),
        str(training.get("sha256", "")),
        str(validation.get("sha256", "")),
    )
    if not all(fingerprints):
        raise ValueError("Candidate must include tokenizer, training-data, and validation-data SHA-256 fingerprints.")
    return (json.dumps(config, sort_keys=True, separators=(",", ":")), *fingerprints)


def _validation_loss(manifest: dict[str, Any]) -> float:
    validation = manifest.get("validation")
    if not isinstance(validation, dict):
        raise ValueError("Candidate has no validation metrics.")
    value = validation.get("average_completion_cross_entropy")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise ValueError("Candidate validation completion cross-entropy is missing or non-finite.")
    return float(value)


def _create_output_directory(output_dir: Path, artifact_root: Path) -> Path:
    """Create a fresh output directory without deleting or overwriting existing data."""
    if output_dir.is_symlink():
        raise ValueError("Output directory cannot be a symlink.")
    output = output_dir.resolve()
    if output == artifact_root or artifact_root in output.parents:
        raise ValueError("Output directory must be outside the source artifact tree.")
    if output.exists():
        raise FileExistsError(
            f"Output path already exists; refusing to delete or overwrite it: {output}"
        )
    output.mkdir(parents=True, exist_ok=False)
    return output


def select_checkpoint(artifact_root: Path, output_dir: Path, report_path: Path) -> dict[str, Any]:
    root = artifact_root.resolve(strict=True)
    if not root.is_dir() or artifact_root.is_symlink():
        raise ValueError("Artifact root must be a regular directory, not a symlink.")
    candidates: list[dict[str, Any]] = []
    for manifest_path in sorted(root.rglob("model-manifest.json")):
        model_dir = manifest_path.parent
        if model_dir.is_symlink():
            raise ValueError(f"Candidate model directory is a symlink: {model_dir}")
        audit = audit_model_dir(model_dir, require_training_lineage=True)
        if audit.get("status") != "passed":
            raise ValueError(f"Checkpoint audit failed for {model_dir}: {audit.get('errors', [])}")
        manifest = _read_manifest(model_dir)
        loss = _validation_loss(manifest)
        signature = _comparable_signature(manifest)
        checkpoint = model_dir / "checkpoint.pt"
        digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
        candidates.append({
            "directory": str(model_dir.relative_to(root)),
            "model_dir": model_dir,
            "manifest": manifest,
            "signature": signature,
            "validation_loss": loss,
            "checkpoint_sha256": digest,
            "training_steps": int(manifest.get("training", {}).get("total_steps", 0)),
        })
    if not candidates:
        raise ValueError("No model-manifest.json candidates found.")
    if len(candidates) != 2:
        raise ValueError(f"Expected exactly two snapshots from one sequentially trained model; found {len(candidates)}.")
    if any(item["training_steps"] <= 0 for item in candidates):
        raise ValueError("Every candidate must have positive recorded training steps.")
    lineage = sorted(candidates, key=lambda item: item["training_steps"])
    first, second = lineage
    first_training = first["manifest"].get("training", {})
    second_training = second["manifest"].get("training", {})
    if int(first_training.get("resumed_from_step", -1)) != 0:
        raise ValueError("First snapshot must be the initial training segment with resumed_from_step=0.")
    if first_training.get("resumed_from_checkpoint_sha256") not in (None, ""):
        raise ValueError("First snapshot must not claim a previous checkpoint parent.")
    if int(second_training.get("resumed_from_step", -1)) != first["training_steps"]:
        raise ValueError("Second snapshot does not resume from the first snapshot's recorded training step.")
    if second_training.get("resumed_from_checkpoint_sha256") != first["checkpoint_sha256"]:
        raise ValueError("Second snapshot checkpoint parent hash does not match the first snapshot.")
    if second_training.get("rng_state_restored") is not True:
        raise ValueError("Second snapshot did not restore the first snapshot's saved RNG state.")
    if second["training_steps"] <= first["training_steps"]:
        raise ValueError("Sequential model training must advance the cumulative optimizer step count.")
    signatures = {item["signature"] for item in candidates}
    if len(signatures) != 1:
        raise ValueError(
            "Candidates are not comparable: model architecture, tokenizer, training-data "
            "fingerprint, or validation-data fingerprint differs."
        )
    candidates.sort(key=lambda item: (item["validation_loss"], -item["training_steps"], item["checkpoint_sha256"]))
    selected = candidates[0]
    output = _create_output_directory(output_dir, root)
    for name in BUNDLE_FILES:
        source = selected["model_dir"] / name
        if source.is_symlink() or not source.is_file():
            raise ValueError(f"Candidate is missing a safe regular bundle file: {name}")
        shutil.copy2(source, output / name)
    selected_audit = audit_model_dir(output, require_training_lineage=True)
    if selected_audit.get("status") != "passed":
        raise ValueError(f"Selected output bundle failed its second integrity audit: {selected_audit.get('errors', [])}")
    report = {
        "status": "selected_one_canonical_checkpoint",
        "candidate_count": len(candidates),
        "selection_metric": "lowest average_completion_cross_entropy on the same held-out validation split",
        "selected": {
            "source_directory": selected["directory"],
            "checkpoint_sha256": selected["checkpoint_sha256"],
            "training_steps": selected["training_steps"],
            "validation_loss": selected["validation_loss"],
            "architecture": selected["manifest"].get("architecture"),
        },
        "candidates": [
            {
                "source_directory": item["directory"],
                "checkpoint_sha256": item["checkpoint_sha256"],
                "training_steps": item["training_steps"],
                "validation_loss": item["validation_loss"],
            }
            for item in candidates
        ],
        "selected_bundle_audit": selected_audit,
        "lineage": {"status": "verified_sequential_single_model", "first_checkpoint_sha256": first["checkpoint_sha256"], "second_parent_sha256": second_training.get("resumed_from_checkpoint_sha256"), "first_total_steps": first["training_steps"], "second_total_steps": second["training_steps"], "rng_state_restored": True},
        "scope_note": "Exactly one selected checkpoint is used for both Phase 6 tests. Candidate snapshots are proven to share one sequential optimizer/RNG lineage; selection does not certify coding quality.",
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Select one comparable Phase 6 model checkpoint.")
    parser.add_argument("--artifact-root", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = select_checkpoint(args.artifact_root, args.output_dir, args.report)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.exit(2, f"checkpoint selection failed: {exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
