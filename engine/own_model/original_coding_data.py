"""Generate original, deterministic coding curriculum examples.

All prompts, solutions and explanations are authored in this repository.
No network access, external datasets, hosted models or user code execution.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import random
import re
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO original authored coding curriculum"
LICENSE = "CC0-1.0"
VERSION = "1.0.0"
CATEGORIES = (
    "python-functions", "debugging", "algorithms", "data-structures",
    "unit-testing", "code-review", "software-design", "sql-data-modeling",
)
LOCALE_WRAPPERS = {
    "en": "Task: {task}",
    "roman-ur": "Kaam: {task}",
    "ur": "کام: {task}",
}
SECRET_RE = re.compile(r"-----BEGIN .*PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{20,}\b|\bAKIA[0-9A-Z]{16}\b")


def _python_task(category: str, locale: str, task: str, code: str,
                 explanation: str, expected: str) -> dict:
    prompt = LOCALE_WRAPPERS[locale].format(task=task)
    text = (
        f"Category: {category}\nLocale: {locale}\n"
        f"Prompt: {prompt}\nReference solution (Python 3):\n"
        f"```python\n{code}\n```\n"
        f"Explanation: {explanation}\nExpected result: {expected}"
    )
    return _record(category, locale, prompt, text, code, "python", explanation, expected)


def _sql_task(locale: str, task: str, code: str, explanation: str, expected: str) -> dict:
    prompt = LOCALE_WRAPPERS[locale].format(task=task)
    text = (
        f"Category: sql-data-modeling\nLocale: {locale}\nPrompt: {prompt}\n"
        f"Reference solution (read-only SQL):\n```sql\n{code}\n```\n"
        f"Explanation: {explanation}\nExpected result: {expected}"
    )
    return _record("sql-data-modeling", locale, prompt, text, code, "sql", explanation, expected)


def _record(category: str, locale: str, prompt: str, text: str, solution: str,
            language: str, explanation: str, expected: str) -> dict:
    canonical = "\n".join((category, locale, prompt, solution, expected))
    return {
        "task_id": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "prompt": prompt,
        "text": text,
        "solution": solution,
        "solution_language": language,
        "explanation": explanation,
        "expected_answer": expected,
        "category": category,
        "locale": locale,
        "language": locale,
        "source": SOURCE,
        "license": LICENSE,
        "generator_version": VERSION,
        "source_type": "project-authored-synthetic",
    }


def _build(category: str, r: random.Random, locale: str) -> dict:
    if category == "python-functions":
        fee, price = r.randint(1, 15), r.randint(20, 200)
        total = price + fee
        code = f"def total_with_fee(price: int, fee: int) -> int:\n    return price + fee\n\nprint(total_with_fee({price}, {fee}))"
        return _python_task(category, locale, f"Write a typed function that adds a fee of {fee} to a price of {price}; show the result.", code,
                            "The function returns the sum of its two integer inputs; the call supplies the generated values.", str(total))
    if category == "debugging":
        values = [r.randint(1, 30) for _ in range(3)]
        expected = sum(values) / len(values)
        code = ("def safe_average(values: list[float]) -> float | None:\n"
                "    if not values:\n        return None\n"
                "    return sum(values) / len(values)\n\n"
                f"print(safe_average({values!r}))")
        return _python_task(category, locale, f"Fix an average function so an empty list is handled safely, then calculate the average of {values}.",
                            code, "An empty input returns None; otherwise sum is divided by the number of items.", str(expected))
    if category == "algorithms":
        values = sorted(r.sample(range(1, 100), 7))
        target = r.choice(values)
        index = values.index(target)
        code = ("def binary_search(items: list[int], target: int) -> int:\n"
                "    low, high = 0, len(items) - 1\n"
                "    while low <= high:\n"
                "        mid = (low + high) // 2\n"
                "        if items[mid] == target:\n            return mid\n"
                "        if items[mid] < target:\n            low = mid + 1\n"
                "        else:\n            high = mid - 1\n"
                "    return -1\n\n"
                f"print(binary_search({values!r}, {target}))")
        return _python_task(category, locale, f"Implement iterative binary search for sorted list {values} and target {target}. Return the matching zero-based index.",
                            code, "Binary search halves the remaining interval after each comparison; the target is at the reported index.", str(index))
    if category == "data-structures":
        words = [r.choice(["amber", "blue", "green", "silver"]) for _ in range(6)]
        counts = {word: words.count(word) for word in sorted(set(words))}
        code = ("def frequency_map(items: list[str]) -> dict[str, int]:\n"
                "    counts: dict[str, int] = {}\n"
                "    for item in items:\n        counts[item] = counts.get(item, 0) + 1\n"
                "    return counts\n\n"
                f"print(frequency_map({words!r}))")
        return _python_task(category, locale, f"Build a dictionary frequency counter for {words}.",
                            code, "Each item increments its own dictionary entry; unseen keys start at zero.", repr(counts))
    if category == "unit-testing":
        number = r.randint(2, 100) * 2
        code = ("def is_even(value: int) -> bool:\n    return value % 2 == 0\n\n"
                "def test_is_even() -> None:\n"
                f"    assert is_even({number}) is True\n"
                f"    assert is_even({number + 1}) is False\n"
                "    assert is_even(0) is True")
        return _python_task(category, locale, f"Write a function and three assertions proving that {number} is even, the next integer is odd, and zero is even.",
                            code, "The modulo operator checks the remainder after division by two; each assertion checks a distinct boundary or parity case.",
                            "All three assertions pass.")
    if category == "code-review":
        default = r.randint(1, 9)
        code = ("def append_item(item: str, items: list[str] | None = None) -> list[str]:\n"
                "    if items is None:\n        items = []\n"
                "    items.append(item)\n    return items\n\n"
                f"print(append_item('item-{default}'))")
        return _python_task(category, locale, "Review a function that appends to a list. Avoid a mutable default argument and explain why the corrected version is safe.",
                            code, "A None default creates a fresh list per call. A mutable list default would be shared across calls.",
                            f"['item-{default}']")
    if category == "software-design":
        minimum = r.randint(10, 50)
        amount = r.randint(minimum, minimum + 100)
        code = ("def eligible_for_free_shipping(subtotal: float, threshold: float) -> bool:\n"
                "    if subtotal < 0 or threshold < 0:\n        raise ValueError('amounts must be non-negative')\n"
                "    return subtotal >= threshold\n\n"
                f"print(eligible_for_free_shipping({amount}, {minimum}))")
        return _python_task(category, locale, f"Design a pure, reusable shipping eligibility function. Reject negative amounts; threshold is {minimum} and subtotal is {amount}.",
                            code, "The function has no I/O or global state, validates its inputs, and returns a boolean based on the threshold.",
                            "True")
    raise ValueError(f"Unsupported category: {category}")


def _build_sql(r: random.Random, locale: str) -> dict:
    status = r.choice(["pending", "paid", "shipped", "cancelled"])
    code = ("SELECT status, COUNT(*) AS order_count\n"
            "FROM orders\n"
            "WHERE status = '" + status + "'\n"
            "GROUP BY status;")
    return _sql_task(locale, f"Given an orders table, count rows whose status is {status!r}. Use a read-only query.",
                     code, "WHERE filters the requested status before GROUP BY aggregates matching rows.",
                     f"One grouped row for status {status}; order_count equals the number of matching rows.")


def validate_record(row: dict) -> list[str]:
    errors = []
    for field in ("task_id", "prompt", "text", "solution", "expected_answer", "category", "locale", "source", "license"):
        if not isinstance(row.get(field), str) or not row[field].strip():
            errors.append(f"missing_or_empty:{field}")
    if row.get("license") != LICENSE or row.get("source_type") != "project-authored-synthetic":
        errors.append("provenance_policy_mismatch")
    if SECRET_RE.search(row.get("text", "")):
        errors.append("secret_pattern")
    if row.get("solution_language") == "python":
        try:
            ast.parse(row["solution"])
        except (SyntaxError, TypeError) as exc:
            errors.append(f"python_syntax:{type(exc).__name__}")
    elif row.get("solution_language") == "sql":
        sql = row.get("solution", "").strip().casefold()
        if not sql.startswith("select ") or re.search(r"\b(insert|update|delete|drop|alter|truncate)\b", sql):
            errors.append("sql_not_read_only_select")
    else:
        errors.append("unsupported_solution_language")
    return errors


def generate_examples(per_category: int, *, seed: int) -> list[dict]:
    if per_category < 3:
        raise ValueError("per_category must be at least 3")
    rows = []
    for index, category in enumerate(CATEGORIES):
        rng = random.Random(seed + (index + 1) * 7919)
        for item_index in range(per_category):
            locale = ("en", "roman-ur", "ur")[item_index % 3]
            row = _build_sql(rng, locale) if category == "sql-data-modeling" else _build(category, rng, locale)
            errors = validate_record(row)
            if errors:
                raise ValueError(f"Generated invalid record {row.get('task_id')}: {errors}")
            rows.append(row)
    rows.sort(key=lambda row: row["task_id"])
    if len({row["task_id"] for row in rows}) != len(rows):
        raise ValueError("Generator produced duplicate task IDs")
    return rows


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def build_corpus(output_dir: Path, *, per_category: int = 250, seed: int = 20270101) -> dict:
    rows = generate_examples(per_category, seed=seed)
    rng = random.Random(seed ^ 0xC0DEC0DE)
    rng.shuffle(rows)
    n = len(rows)
    train_end, validation_end = int(n * .8), int(n * .9)
    splits = {"train": rows[:train_end], "validation": rows[train_end:validation_end], "test": rows[validation_end:]}
    for name, split_rows in splits.items():
        if not split_rows:
            raise ValueError(f"Empty {name} split")
        _write_jsonl(output_dir / f"{name}.jsonl", split_rows)
    counts = {category: sum(row["category"] == category for row in rows) for category in CATEGORIES}
    locales = {locale: sum(row["locale"] == locale for row in rows) for locale in ("en", "roman-ur", "ur")}
    report = {
        "dataset_version": VERSION, "source": SOURCE, "license": LICENSE,
        "source_policy": "project-authored-only; no external data; no network",
        "seed": seed, "total": n, "per_category": per_category,
        "category_counts": counts, "locale_counts": locales,
        "split_counts": {name: len(value) for name, value in splits.items()},
        "invalid_records": 0, "duplicate_task_ids": 0,
        "training_started": False, "model_learning_claim": False,
    }
    (output_dir / "coding-corpus-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate original coding curriculum without network access.")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--per-category", type=int, default=250)
    parser.add_argument("--seed", type=int, default=20270101)
    args = parser.parse_args()
    print(json.dumps(build_corpus(args.output_dir, per_category=args.per_category, seed=args.seed), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
