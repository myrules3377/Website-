"""Generate reproducible original coding curriculum without external data or network access."""
from __future__ import annotations
import argparse, ast, builtins, contextlib, hashlib, io, json, math, random, re
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO original authored coding curriculum"
LICENSE = "CC0-1.0"
VERSION = "1.0.1"
CATEGORIES = ("python-functions", "debugging", "algorithms", "data-structures", "unit-testing", "code-review", "software-design", "sql-data-modeling", "state-machines", "file-processing", "api-design", "plugin-architecture")
LOCALE_WRAPPERS = {"en": "Task: {task}", "roman-ur": "Kaam: {task}", "ur": "کام: {task}"}
SECRET_RE = re.compile(r"-----BEGIN .*PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{20,}\b|\bAKIA[0-9A-Z]{16}\b")

def _record(category, locale, prompt, text, solution, language, explanation, expected):
    canonical = "\n".join((category, locale, prompt, solution, expected))
    return {"task_id": hashlib.sha256(canonical.encode("utf-8")).hexdigest(), "prompt": prompt,
            "text": text, "solution": solution, "solution_language": language,
            "explanation": explanation, "expected_answer": expected, "category": category,
            "locale": locale, "language": locale, "source": SOURCE, "license": LICENSE,
            "generator_version": VERSION, "source_type": "project-authored-synthetic"}

def _python_task(category, locale, task, code, explanation, expected):
    prompt = LOCALE_WRAPPERS[locale].format(task=task)
    text = f"Category: {category}\nLocale: {locale}\nPrompt: {prompt}\nReference solution (Python 3):\n{code}\nExplanation: {explanation}\nExpected result: {expected}"
    return _record(category, locale, prompt, text, code, "python", explanation, expected)

def _sql_task(locale, task, code, explanation, expected):
    prompt = LOCALE_WRAPPERS[locale].format(task=task)
    text = f"Category: sql-data-modeling\nLocale: {locale}\nPrompt: {prompt}\nReference solution (read-only SQL):\n{code}\nExplanation: {explanation}\nExpected result: {expected}"
    return _record("sql-data-modeling", locale, prompt, text, code, "sql", explanation, expected)

def _build(category, r, locale):
    if category == "python-functions":
        fee, price = r.randint(1, 500), r.randint(100, 100000)
        code = f"def total_with_fee(price: int, fee: int) -> int:\n    return price + fee\n\nprint(total_with_fee({price}, {fee}))"
        return _python_task(category, locale, f"Write a typed function that adds a fee of {fee} to a price of {price}; show the result.", code, "The function returns the sum of its two integer inputs.", str(price + fee))
    if category == "debugging":
        values = [r.randint(1, 300) for _ in range(3)]
        expected = sum(values) / len(values)
        code = ("def safe_average(values: list[float]) -> float | None:\n    if not values:\n        return None\n    return sum(values) / len(values)\n\n" + f"print(safe_average({values!r}))")
        return _python_task(category, locale, f"Correct an average function so empty input is handled safely; calculate the average of {values}.", code, "Empty input returns None; otherwise sum is divided by the number of items.", str(expected))
    if category == "algorithms":
        values = sorted(r.sample(range(1, 10000), 9)); target = r.choice(values); index = values.index(target)
        code = ("def binary_search(items: list[int], target: int) -> int:\n    low, high = 0, len(items) - 1\n    while low <= high:\n        mid = (low + high) // 2\n        if items[mid] == target:\n            return mid\n        if items[mid] < target:\n            low = mid + 1\n        else:\n            high = mid - 1\n    return -1\n\n" + f"print(binary_search({values!r}, {target}))")
        return _python_task(category, locale, f"Implement iterative binary search for sorted list {values} and target {target}. Return its zero-based index.", code, "Binary search halves the remaining interval after each comparison.", str(index))
    if category == "data-structures":
        words = [r.choice(["amber", "blue", "green", "silver", "violet", "copper"]) for _ in range(12)]
        counts = {word: words.count(word) for word in sorted(set(words))}
        code = ("def frequency_map(items: list[str]) -> dict[str, int]:\n    counts: dict[str, int] = {}\n    for item in items:\n        counts[item] = counts.get(item, 0) + 1\n    return counts\n\n" + f"print(frequency_map({words!r}))")
        return _python_task(category, locale, f"Build a dictionary frequency counter for {words}.", code, "Each item increments its dictionary entry; unseen keys start at zero.", repr(counts))
    if category == "unit-testing":
        number = r.randint(2, 5000) * 2
        code = ("def is_even(value: int) -> bool:\n    return value % 2 == 0\n\ndef test_is_even() -> None:\n" + f"    assert is_even({number}) is True\n    assert is_even({number + 1}) is False\n    assert is_even(0) is True")
        return _python_task(category, locale, f"Write a function and three assertions proving {number} is even, the next integer is odd, and zero is even.", code, "Modulo-two checks parity; assertions cover even, odd and zero.", "All three assertions pass.")
    if category == "code-review":
        marker = r.randint(10000, 99999)
        code = ("def append_item(item: str, items: list[str] | None = None) -> list[str]:\n    if items is None:\n        items = []\n    items.append(item)\n    return items\n\n" + f"print(append_item('item-{marker}'))")
        return _python_task(category, locale, "Review an append function. Avoid a mutable default argument and explain why the corrected version is safe.", code, "A None default creates a fresh list per call; a mutable list default would be shared.", f"['item-{marker}']")
    if category == "software-design":
        threshold = r.randint(10, 5000); subtotal = r.randint(threshold, threshold + 10000)
        code = ("def eligible_for_free_shipping(subtotal: float, threshold: float) -> bool:\n    if subtotal < 0 or threshold < 0:\n        raise ValueError('amounts must be non-negative')\n    return subtotal >= threshold\n\n" + f"print(eligible_for_free_shipping({subtotal}, {threshold}))")
        return _python_task(category, locale, f"Design a pure shipping eligibility function. Reject negative amounts; threshold={threshold}, subtotal={subtotal}.", code, "The function validates inputs, has no I/O or global state, and returns a boolean.", "True")
    if category == "state-machines":
        initial = r.randint(1, 5); event = r.choice(["approve", "reject", "cancel"])
        transitions = {"draft": {"approve": "published", "reject": "draft", "cancel": "cancelled"},
                       "published": {"approve": "published", "reject": "published", "cancel": "cancelled"},
                       "cancelled": {"approve": "cancelled", "reject": "cancelled", "cancel": "cancelled"}}
        target = transitions["draft"][event]
        code = ("TRANSITIONS = " + repr(transitions) + "\n\ndef transition(state: str, event: str) -> str:\n    return TRANSITIONS.get(state, {}).get(event, state)\n\n" +
                f"print(transition('draft', {event!r}))")
        return _python_task(category, locale, f"Implement a safe state transition table for a workflow; apply event {event!r} to state 'draft'.", code,
                            "A transition table makes allowed state changes explicit; unknown events preserve the current state.", target)
    if category == "file-processing":
        values = [r.randint(-100, 100) for _ in range(8)]
        expected = sorted(set(values))
        code = ("def normalize_values(values: list[int]) -> list[int]:\n    return sorted(set(values))\n\n" +
                f"print(normalize_values({values!r}))")
        return _python_task(category, locale, f"Write a deterministic data-cleaning function that removes duplicates and sorts {values}.", code,
                            "A set removes duplicates and sorted returns a stable ascending list.", repr(expected))
    if category == "api-design":
        minimum = r.randint(1, 100); amount = r.randint(0, 200)
        expected = {"ok": amount >= minimum, "amount": amount}
        code = ("def validate_request(payload: dict[str, int], minimum: int) -> dict[str, object]:\n"
                "    amount = payload.get('amount')\n"
                "    if not isinstance(amount, int) or isinstance(amount, bool) or amount < 0:\n"
                "        return {'ok': False, 'error': 'invalid_amount'}\n"
                "    return {'ok': amount >= minimum, 'amount': amount}\n\n" +
                f"print(validate_request({{'amount': {amount}}}, {minimum}))")
        return _python_task(category, locale, f"Design a request validator for amount={amount} with minimum={minimum}; reject missing, non-integer, boolean and negative values.", code,
                            "Validate input types and range before applying business rules.", repr(expected))
    if category == "plugin-architecture":
        plugin = r.choice(["exporter", "validator", "formatter", "notifier"])
        code = ("from typing import Protocol\n\nclass Plugin(Protocol):\n    def run(self, value: str) -> str: ...\n\ndef execute(plugin: Plugin, value: str) -> str:\n"
                "    return plugin.run(value)\n\nclass UppercasePlugin:\n    def run(self, value: str) -> str:\n        return value.upper()\n\n"
                "print(execute(UppercasePlugin(), 'vip'))")
        return _python_task(category, locale, f"Create an extensible plugin interface for a {plugin} component using a Protocol and a small implementation.", code,
                            "The host depends on a protocol rather than a concrete plugin, allowing implementations to be swapped.", "VIP")
    raise ValueError(f"Unsupported category: {category}")

def _build_sql(r, locale):
    status = r.choice(["pending", "paid", "shipped", "cancelled"])
    minimum_total, lookback_days = r.randint(1, 5000), r.randint(1, 365)
    code = (f"SELECT status, COUNT(*) AS order_count\nFROM orders\nWHERE status = '{status}'\n"
            f"  AND total_amount >= {minimum_total}\n"
            f"  AND created_at >= CURRENT_DATE - INTERVAL '{lookback_days}' DAY\nGROUP BY status;")
    return _sql_task(locale, f"Count {status!r} orders with total_amount at least {minimum_total} created in the last {lookback_days} days. Use read-only SQL.",
                     code, "WHERE filters status, amount and date before GROUP BY aggregates matching rows.",
                     "The result count equals the rows satisfying all three filters.")


def _semantic_check_generated(row):
    """Execute only this module's fixed, project-authored Python templates in a restricted namespace."""
    if row.get("solution_language") == "sql":
        return True  # validate_record separately enforces read-only SELECT syntax.
    if row.get("solution_language") != "python":
        return False

    allowed_names = (
        "abs", "all", "any", "bool", "dict", "enumerate", "float", "int",
        "isinstance", "len", "list", "max", "min", "object", "print",
        "range", "set", "sorted", "str", "sum", "tuple", "type", "ValueError",
        "__build_class__",
    )
    safe_builtins = {name: getattr(builtins, name) for name in allowed_names}

    def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "typing":
            return builtins.__import__(name, globals, locals, fromlist, level)
        raise ImportError("Generated curriculum import is not permitted: " + name)

    safe_builtins["__import__"] = safe_import
    namespace = {"__builtins__": safe_builtins, "__name__": "__main__"}
    output = io.StringIO()
    try:
        tree = ast.parse(row["solution"])
        with contextlib.redirect_stdout(output):
            exec(compile(tree, "<project-authored-example>", "exec"), namespace, namespace)
            for name, value in list(namespace.items()):
                if name.startswith("test_") and callable(value):
                    value()
        actual = output.getvalue().strip()
        expected = row["expected_answer"].strip()
        category = row.get("category")
        if category == "unit-testing":
            return actual == "" and expected == "All three assertions pass."
        if category == "debugging":
            return math.isclose(float(actual), float(expected), rel_tol=1e-12, abs_tol=1e-12)
        try:
            return ast.literal_eval(actual) == ast.literal_eval(expected)
        except (ValueError, SyntaxError):
            return actual == expected
    except Exception:
        return False

def validate_record(row):
    errors = []
    for field in ("task_id", "prompt", "text", "solution", "expected_answer", "category", "locale", "source", "license"):
        if not isinstance(row.get(field), str) or not row[field].strip(): errors.append(f"missing_or_empty:{field}")
    if row.get("license") != LICENSE or row.get("source_type") != "project-authored-synthetic": errors.append("provenance_policy_mismatch")
    if SECRET_RE.search(row.get("text", "")): errors.append("secret_pattern")
    if row.get("solution_language") == "python":
        try: ast.parse(row["solution"])
        except (SyntaxError, TypeError): errors.append("python_syntax")
    elif row.get("solution_language") == "sql":
        sql = row.get("solution", "").strip().casefold()
        if not sql.startswith("select ") or re.search(r"\b(insert|update|delete|drop|alter|truncate)\b", sql): errors.append("sql_not_read_only_select")
    else: errors.append("unsupported_solution_language")
    return errors

def generate_examples(per_category, *, seed):
    if per_category < 3: raise ValueError("per_category must be at least 3")
    rows = []
    for offset, category in enumerate(CATEGORIES):
        rng = random.Random(seed + (offset + 1) * 7919)
        for item_index in range(per_category):
            locale = ("en", "roman-ur", "ur")[item_index % 3]
            row = _build_sql(rng, locale) if category == "sql-data-modeling" else _build(category, rng, locale)
            old_prompt = row["prompt"]
            row["prompt"] = f"{old_prompt} [Scenario {item_index + 1:04d}]"
            row["text"] = row["text"].replace(old_prompt, row["prompt"], 1)
            canonical = "\n".join((row["category"], row["locale"], row["prompt"], row["solution"], row["expected_answer"]))
            row["task_id"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            errors = validate_record(row)
            if errors: raise ValueError(f"Invalid generated record: {errors}")
            if not _semantic_check_generated(row):
                raise ValueError(f"Generated solution does not match its expected answer: {row['task_id']}")
            rows.append(row)
    rows.sort(key=lambda row: row["task_id"])
    if len({row["task_id"] for row in rows}) != len(rows): raise ValueError("Generator produced duplicate task IDs")
    return rows

def _write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

def build_corpus(output_dir, *, per_category=250, seed=20270101):
    rows = generate_examples(per_category, seed=seed)
    random.Random(seed ^ 0xC0DEC0DE).shuffle(rows)
    total = len(rows); train_end = int(total * .8); validation_end = int(total * .9)
    splits = {"train": rows[:train_end], "validation": rows[train_end:validation_end], "test": rows[validation_end:]}
    for name, split_rows in splits.items():
        if not split_rows: raise ValueError(f"Empty {name} split")
        _write_jsonl(output_dir / f"{name}.jsonl", split_rows)
    report = {"dataset_version": VERSION, "source": SOURCE, "license": LICENSE,
              "source_policy": "project-authored-only; no external datasets; no network",
              "seed": seed, "total": total, "per_category": per_category,
              "category_counts": {cat: sum(row["category"] == cat for row in rows) for cat in CATEGORIES},
              "locale_counts": {loc: sum(row["locale"] == loc for row in rows) for loc in ("en", "roman-ur", "ur")},
              "split_counts": {name: len(value) for name, value in splits.items()},
              "semantic_validation": {
                  "python_examples_executed": sum(row["solution_language"] == "python" for row in rows),
                  "python_examples_passed": sum(row["solution_language"] == "python" for row in rows),
                  "sql_read_only_records_schema_checked": sum(row["solution_language"] == "sql" for row in rows),
                  "failures": 0
              },
              "invalid_records": 0, "duplicate_task_ids": 0, "training_started": False, "model_learning_claim": False}
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "coding-corpus-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report

def main():
    parser = argparse.ArgumentParser(description="Generate original coding examples without network access.")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--per-category", type=int, default=250)
    parser.add_argument("--seed", type=int, default=20270101)
    args = parser.parse_args()
    print(json.dumps(build_corpus(args.output_dir, per_category=args.per_category, seed=args.seed), ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
