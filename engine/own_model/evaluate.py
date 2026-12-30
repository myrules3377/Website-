"""Evaluate a verified project-owned checkpoint on a held-out JSONL corpus."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import torch
import torch.nn.functional as F

from .inference import load_owned_model


def load_eval_texts(path: Path) -> list[str]:
    texts = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_number}") from exc
        if not isinstance(record, dict) or not isinstance(record.get("text"), str) or not record["text"].strip():
            raise ValueError(f"Line {line_number} must contain non-empty text")
        if not all(isinstance(record.get(field), str) and record[field].strip()
                   for field in ("source", "license")):
            raise ValueError(f"Line {line_number} must include source and license provenance")
        texts.append(record["text"])
    if not texts:
        raise ValueError("Held-out dataset contains no examples")
    return texts


@torch.inference_mode()
def evaluate(model_dir: Path, data_path: Path, device: str = "cpu", *, quantize_cpu: bool = False) -> dict:
    model, tokenizer, manifest = load_owned_model(model_dir, device=device, quantize=quantize_cpu)
    model.eval()
    context = int(model.config["context_length"])
    total_loss = 0.0
    total_tokens = 0
    texts = load_eval_texts(data_path)
    for text in texts:
        tokens = tokenizer.encode(text)
        for start in range(0, len(tokens) - 1, context):
            segment = tokens[start : start + context + 1]
            if len(segment) < 2:
                continue
            inputs = segment[:-1]
            targets = segment[1:]
            x = torch.tensor([inputs], dtype=torch.long, device=device)
            y = torch.tensor([targets], dtype=torch.long, device=device)
            logits, _ = model(x)
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1), reduction="sum")
            total_loss += float(loss.item())
            total_tokens += len(targets)
    average_loss = total_loss / total_tokens
    return {
        "model_name": manifest.get("model_name", "MY OWN Coding Model"),
        "architecture": manifest.get("architecture"),
        "checkpoint_sha256": manifest["checkpoint"]["sha256"],
        "dataset": data_path.name,
        "examples": len(texts),
        "tokens_scored": total_tokens,
        "average_cross_entropy": average_loss,
        "perplexity": math.exp(min(average_loss, 50.0)),
        "device": device,
        "quantized_int8": quantize_cpu,
        "context_length": context,
        "position_encoding": model.config.get("position_encoding"),
        "tokenizer_type": manifest.get("tokenizer", {}).get("type", "utf8-byte-v1"),
        "quality_note": "Perplexity is a diagnostic metric, not proof of coding ability. Use representative held-out coding tasks and functional tests for acceptance.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Score a verified owned-model checkpoint on held-out JSONL text.")
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--quantize-cpu", action="store_true",
                        help="Apply dynamic INT8 quantization to Linear layers; CPU only.")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.quantize_cpu and args.device != "cpu":
        parser.error("--quantize-cpu requires --device=cpu")
    report = evaluate(args.model_dir, args.data, args.device, quantize_cpu=args.quantize_cpu)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
