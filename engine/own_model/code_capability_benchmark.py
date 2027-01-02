"""Functional held-out code-generation benchmark for locally trained checkpoints."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from .isolated_code_execution import run_python
from .inference import generate_text, load_owned_model

TASKS = [
    ("add_numbers", "Write only Python code defining add_numbers(a, b), returning their sum.", "assert add_numbers(7, 5) == 12\nassert add_numbers(-2, 8) == 6"),
    ("is_even", "Write only Python code defining is_even(n), returning True for even integers.", "assert is_even(4) is True\nassert is_even(7) is False"),
    ("reverse_text", "Write only Python code defining reverse_text(text), returning the string reversed.", "assert reverse_text('studi') == 'iduts'\nassert reverse_text('') == ''"),
    ("find_maximum", "Write only Python code defining find_maximum(numbers), returning the largest number in a non-empty list.", "assert find_maximum([3, 9, 2, 7]) == 9\nassert find_maximum([-8, -2, -5]) == -2"),
    ("count_vowels", "Write only Python code defining count_vowels(text), counting a e i o u case-insensitively.", "assert count_vowels('Education') == 5\nassert count_vowels('rhythm') == 0"),
    ("factorial", "Write only Python code defining factorial(n), returning n factorial for non-negative integers.", "assert factorial(5) == 120\nassert factorial(0) == 1"),
    ("remove_duplicates", "Write only Python code defining remove_duplicates(items), preserving first-seen order.", "assert remove_duplicates([1, 2, 1, 3, 2]) == [1, 2, 3]\nassert remove_duplicates([]) == []"),
    ("sort_numbers", "Write only Python code defining sort_numbers(numbers), returning a new list sorted ascending.", "assert sort_numbers([4, 1, 3, 2]) == [1, 2, 3, 4]\nassert sort_numbers([]) == []"),
    ("count_words", "Write only Python code defining count_words(text), counting whitespace-separated words.", "assert count_words('one two three') == 3\nassert count_words('') == 0"),
    ("fibonacci", "Write only Python code defining fibonacci(n), returning the first n Fibonacci numbers starting with zero.", "assert fibonacci(6) == [0, 1, 1, 2, 3, 5]\nassert fibonacci(1) == [0]"),
]

def clean_completion(value: str) -> str:
    text = value.strip()
    fence = chr(96) * 3
    if text.startswith(fence) and text.endswith(fence):
        lines = text.splitlines()
        if lines and lines[0].strip().lower() in (fence, fence + "python", fence + "py"):
            return "\n".join(lines[1:-1]).strip()
    return text

def evaluate_checkpoint(model_dir: Path, max_new_tokens: int = 96) -> dict:
    model, tokenizer, manifest = load_owned_model(model_dir, device="cpu")
    results = []
    for name, prompt, tests in TASKS:
        full = generate_text(model, tokenizer, prompt, max_new_tokens=max_new_tokens,
                             temperature=1.0, top_k=1, do_sample=False)
        completion = full[len(prompt):] if full.startswith(prompt) else full
        code = clean_completion(completion)
        sandbox = run_python(code + "\n\n" + tests) if code else None
        results.append({
            "task": name, "generated_characters": len(code),
            "completion_preview": code[:500],
            "status": sandbox.status if sandbox else "FAIL",
            "reason": sandbox.reason if sandbox else "empty_completion",
            "stdout": sandbox.stdout[-1000:] if sandbox else "",
            "stderr": sandbox.stderr[-1000:] if sandbox else "",
        })
    passed = sum(row["status"] == "PASS" for row in results)
    return {
        "checkpoint_sha256": manifest.get("checkpoint", {}).get("sha256"),
        "training_steps": manifest.get("training", {}).get("steps"),
        "task_count": len(results), "passed": passed,
        "failed": len(results) - passed, "pass_rate": passed / len(results),
        "minimum_50_percent": passed >= 5,
        "acceptance_status": "PASS" if passed >= 5 else "BELOW_50_PERCENT",
        "execution_method": "network-disabled Docker sandbox with exact functional assertions",
        "results": results,
    }

def main() -> int:
    parser = argparse.ArgumentParser(description="Functional 10-task offline Python code-generation benchmark.")
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--max-new-tokens", type=int, default=96)
    args = parser.parse_args()
    if not 16 <= args.max_new_tokens <= 512:
        parser.error("--max-new-tokens must be between 16 and 512")
    report = evaluate_checkpoint(args.model_dir, args.max_new_tokens)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "results"}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
