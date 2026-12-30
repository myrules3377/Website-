"""Command-line smoke runner for the original project-owned model."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import torch
from .audit_checkpoint import audit_model_dir
from .inference import generate_text, load_owned_model


def run(model_dir: Path, prompt: str, *, max_new_tokens: int = 8, device: str = "cpu") -> dict:
    audit = audit_model_dir(model_dir)
    if audit.get("status") != "passed":
        raise ValueError("Checkpoint audit failed: " + "; ".join(audit.get("errors", [])))
    model, tokenizer, manifest = load_owned_model(model_dir, device=device)
    generation = generate_text(
        model, tokenizer, prompt, max_new_tokens=max_new_tokens,
        temperature=1.0, top_k=1, do_sample=False, return_stats=True,
    )
    text = generation["text"]
    generated = text[len(prompt):] if text.startswith(prompt) else text
    return {
        "status": "ok",
        "model_name": manifest.get("model_name"),
        "architecture": manifest.get("architecture"),
        "training_origin": manifest.get("training_origin"),
        "prompt": prompt,
        "output": text,
        "generated_text": generated,
        "generated_tokens": generation["generated_tokens"],
        "max_new_tokens": max_new_tokens,
        "device": device,
        "checkpoint_audit": audit["status"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the audited MY OWN model locally.")
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--max-new-tokens", type=int, default=8)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()
    if not 1 <= args.max_new_tokens <= 64:
        parser.error("--max-new-tokens must be between 1 and 64 for the smoke runner")
    try:
        result = run(args.model_dir, args.prompt, max_new_tokens=args.max_new_tokens, device=args.device)
    except (ValueError, OSError, RuntimeError, KeyError) as exc:
        parser.exit(2, f"inference failed: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
