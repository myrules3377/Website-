"""Benchmark deterministic local reasoning tools on held-out JSONL tasks."""
from __future__ import annotations
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

from .reasoning_tools import solve_structured_reasoning


def normalize_answer(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip()).casefold().rstrip(" .!?؟۔")


def load_tasks(path: Path) -> list[dict]:
    tasks = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_number}") from exc
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("prompt"), str)
            or not isinstance(item.get("expected_answer"), str)
            or not isinstance(item.get("category"), str)
        ):
            raise ValueError(f"Line {line_number} needs prompt, expected_answer and category strings.")
        tasks.append(item)
    if not tasks:
        raise ValueError("Reasoning benchmark contains no tasks.")
    return tasks


def evaluate_tasks(tasks: list[dict]) -> dict:
    by_category: dict[str, dict[str, int]] = defaultdict(
        lambda: {"tasks": 0, "supported": 0, "exact": 0, "unsupported": 0, "wrong": 0}
    )
    results = []
    exact = supported = 0
    for index, task in enumerate(tasks, 1):
        answer = solve_structured_reasoning(task["prompt"])
        category = task["category"]
        metrics = by_category[category]
        metrics["tasks"] += 1
        actual = None if answer is None else answer["answer"]
        exact_match = answer is not None and normalize_answer(actual) == normalize_answer(task["expected_answer"])
        if answer is None:
            metrics["unsupported"] += 1
        else:
            supported += 1
            metrics["supported"] += 1
            if exact_match:
                exact += 1
                metrics["exact"] += 1
            else:
                metrics["wrong"] += 1
        results.append({
            "task": index, "category": category, "locale": task.get("locale", "unspecified"),
            "supported": answer is not None, "expected_answer": task["expected_answer"],
            "actual_answer": actual, "exact_match": exact_match,
            "reasoning_method": None if answer is None else answer["method"],
        })
    total = len(tasks)
    return {
        "task_count": total,
        "supported": supported,
        "unsupported": total - supported,
        "exact_answers": exact,
        "wrong_supported_answers": supported - exact,
        "tool_coverage": supported / total,
        "exact_accuracy_over_all_tasks": exact / total,
        "exact_accuracy_on_supported_tasks": exact / supported if supported else 0.0,
        "by_category": dict(sorted(by_category.items())),
        "results": results,
        "scope_note": (
            "This evaluates deterministic local tools against held-out examples drawn from the same documented task families. "
            "It demonstrates exact performance only on these narrow patterns, not general-purpose reasoning or model intelligence."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Score deterministic reasoning tools on held-out task JSONL.")
    parser.add_argument("--tasks", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--require-exact", action="store_true",
                        help="Return exit code 2 unless every held-out task is supported and exact.")
    args = parser.parse_args()
    report = evaluate_tasks(load_tasks(args.tasks))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in (
        "task_count", "supported", "unsupported", "exact_answers",
        "wrong_supported_answers", "tool_coverage", "exact_accuracy_over_all_tasks",
        "exact_accuracy_on_supported_tasks", "by_category",
    )}, ensure_ascii=False, indent=2))
    if args.require_exact and report["exact_answers"] != report["task_count"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
