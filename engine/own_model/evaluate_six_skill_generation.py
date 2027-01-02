"""Run local checkpoint-only probes against the six-skill held-out curriculum.

This is a smoke/coverage evaluator, not a semantic correctness judge. It never
executes generated code and never promotes a checkpoint.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import torch

from own_model.inference import generate_text, load_owned_model


SKILLS = (
    "python-code-tracing",
    "conditional-logic",
    "mutation-testing",
    "large-code-generation",
    "fault-injection",
    "self-verification",
)


def read_examples(root: Path) -> dict[str, dict[str, dict]]:
    selected: dict[str, dict[str, dict]] = defaultdict(dict)
    for path in sorted(root.glob("*.jsonl")):
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                item = json.loads(line)
                skill = item.get("skill")
                dimension = item.get("dimension")
                if skill not in SKILLS or not isinstance(dimension, str):
                    raise ValueError(f"Unexpected skill/dimension in {path}")
                if dimension not in selected[skill]:
                    if not all(isinstance(item.get(k), str) and item[k].strip()
                               for k in ("prompt", "expected_answer_criteria", "content_sha256")):
                        raise ValueError(f"Incomplete evaluation record: {item.get('example_id')}")
                    selected[skill][dimension] = item
    for skill in SKILLS:
        if len(selected[skill]) != 16:
            raise ValueError(f"{skill}: expected 16 dimensions, found {len(selected[skill])}")
    return selected


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-new-tokens", type=int, default=64)
    args = parser.parse_args()

    torch.set_num_threads(2)
    model, tokenizer, manifest = load_owned_model(args.model_dir, "cpu")
    selected = read_examples(args.dataset_dir)

    # Verify lossless tokenizer behavior across the Studio's supported text types.
    tokenizer_cases = {
        "english": "Explain a Python conditional with an edge case.",
        "roman_urdu": "Is code mein bug kahan hai aur kyun?",
        "urdu": "اس شرط کی جانچ کریں اور وجہ بتائیں۔",
        "code": "if value is None:\n    return False",
    }
    tokenizer_checks = {
        name: tokenizer.decode(tokenizer.encode(value)) == value
        for name, value in tokenizer_cases.items()
    }

    # Verify cached decoding matches full-prefix decoding for the same token stream.
    model.eval()
    probe_ids = torch.tensor([tokenizer.encode("cache verification")[:12]], dtype=torch.long)
    with torch.inference_mode():
        full_logits, _ = model(probe_ids)
        prefix_logits, _, cache = model(probe_ids[:, :-1], use_cache=True)
        next_logits, _, _ = model(probe_ids[:, -1:], past_key_values=cache, use_cache=True)
    kv_cache_max_abs_error = float((full_logits[:, -1, :] - next_logits[:, -1, :]).abs().max().item())
    kv_cache_pass = kv_cache_max_abs_error < 1e-4

    results = []
    started = time.time()
    for skill in SKILLS:
        for dimension in sorted(selected[skill]):
            item = selected[skill][dimension]
            prompt = item["prompt"]
            before = time.time()
            generated = generate_text(
                model, tokenizer, prompt, max_new_tokens=args.max_new_tokens,
                temperature=1.0, top_k=1, do_sample=False,
            )
            completion = generated[len(prompt):] if generated.startswith(prompt) else generated
            completion = completion.strip()
            results.append({
                "skill": skill,
                "dimension": dimension,
                "difficulty": item.get("difficulty"),
                "example_id": item.get("example_id"),
                "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                "completion": completion,
                "completion_nonempty": bool(completion),
                "generated_characters": len(completion),
                "latency_seconds": round(time.time() - before, 4),
                "semantic_correctness": "NOT_SCORED",
                "note": "Generated output is recorded for human review; no external judge or code execution is used.",
            })

    summary = {}
    for skill in SKILLS:
        rows = [row for row in results if row["skill"] == skill]
        summary[skill] = {
            "dimensions_tested": len(rows),
            "nonempty_generations": sum(row["completion_nonempty"] for row in rows),
            "semantic_correctness": "NOT_SCORED",
        }

    report = {
        "model_name": manifest.get("model_name"),
        "checkpoint_sha256": manifest["checkpoint"]["sha256"],
        "architecture": manifest.get("architecture"),
        "training_origin": manifest.get("training_origin"),
        "training_objective": manifest.get("training", {}).get("objective"),
        "training_dataset_examples": manifest.get("training_data", {}).get("examples"),
        "context_length": manifest.get("model_config", {}).get("context_length"),
        "tokenizer_roundtrip": tokenizer_checks,
        "tokenizer_roundtrip_pass": all(tokenizer_checks.values()),
        "kv_cache_max_abs_error": kv_cache_max_abs_error,
        "kv_cache_pass": kv_cache_pass,
        "total_probes": len(results),
        "skill_summary": summary,
        "elapsed_seconds": round(time.time() - started, 3),
        "limitations": [
            "This checkpoint was trained on empathy/listening prompt-and-criteria text, not the six advanced skill datasets.",
            "The six-skill dataset contains prompts and expected-answer criteria, not gold reference answers.",
            "Non-empty generation and runtime checks do not establish semantic correctness or coding ability.",
            "No generated code is executed; no checkpoint is promoted.",
        ],
        "results": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "checkpoint_sha256", "tokenizer_roundtrip_pass", "kv_cache_pass",
        "total_probes", "skill_summary", "elapsed_seconds"
    )}, ensure_ascii=False, indent=2))
    return 0 if report["tokenizer_roundtrip_pass"] and kv_cache_pass and len(results) == 96 else 1


if __name__ == "__main__":
    raise SystemExit(main())
