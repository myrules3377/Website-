"""Five focused Python Functions examples authored for MY OWN VIP AI CODE STUDIO."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO project-authored Python Functions examples"
CASES = [
    {
        "name": "stable_grouping",
        "prompt": "Write group_by_key(records, key_fn) that groups records in first-seen key order and preserves item order within each group. Do not mutate the input. Define behavior for an empty iterable and test repeated keys.",
        "solution": "Build a new insertion-ordered mapping, append each record to its key bucket, and never modify input records or the input container. Test empty input, interleaved duplicate keys, stable key order, and unchanged input.",
        "expected": "For keys a,b,a the groups are a:[first,third], b:[second], with group order a then b; empty input returns an empty mapping."
    },
    {
        "name": "safe_integer_parser",
        "prompt": "Implement parse_positive_int(value) for a local settings loader. Accept an integer or a trimmed decimal string representing an integer greater than zero. Reject booleans, floats, empty strings, signs, decimals, zero, negatives, and unrelated types with a clear ValueError.",
        "solution": "Check bool before int because bool subclasses int; accept positive int values; for strings require a non-empty ASCII decimal representation after trimming and then parse and check positivity. Reject all other types explicitly.",
        "expected": "The string ' 42 ' and integer 42 return 42; True, 4.0, '4.2', '0', '-2', and None raise ValueError."
    },
    {
        "name": "bounded_chunking",
        "prompt": "Create chunks(iterable, size) as a generator that yields lists of at most size elements, consumes the source only as needed, and raises ValueError when size is not a positive integer. Ensure booleans are rejected as sizes.",
        "solution": "Validate size using type(size) is int and size > 0. Accumulate at most size elements per yielded list; do not convert the entire iterable to a list. Yield a final partial chunk only when non-empty.",
        "expected": "chunks(range(5), 2) yields [[0,1],[2,3],[4]]; an empty iterable yields nothing; size 0, -1, True, and 2.5 are rejected."
    },
    {
        "name": "atomic_mapping_update",
        "prompt": "Write update_mapping(original, updates) that returns a new dictionary with updates applied, leaves both inputs unchanged, and handles overlapping keys by letting updates win. Explain and test the precedence rule.",
        "solution": "Create a shallow copy of original, then apply updates to that copy. Do not mutate either argument. Document that update keys take precedence and test overlapping and non-overlapping keys.",
        "expected": "With original={'mode':'safe','tries':2} and updates={'tries':3}, return {'mode':'safe','tries':3}; both inputs remain unchanged."
    },
    {
        "name": "retry_policy_function",
        "prompt": "Implement retry_delays(attempts, base, cap) returning deterministic exponential-backoff delays. Validate attempts as a non-negative integer (excluding bool), base and cap as finite non-negative numbers, and never return a delay above cap.",
        "solution": "Validate types and finite numeric values before calculation. Generate base * 2**index for each attempt and clamp each value to cap. Define attempts=0 as an empty list; reject booleans and invalid numeric values.",
        "expected": "retry_delays(4, 1, 5) returns [1,2,4,5]; retry_delays(0,1,5) returns []; invalid types, negative values, NaN, and infinity raise ValueError."
    }
]

def build_seed_bank():
    rows = []
    for case in CASES:
        canonical = "\\n".join((case["name"], case["prompt"], case["solution"], case["expected"]))
        rows.append({
            "task_id": "vip-python-functions-" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:20],
            "category": "python-functions",
            "dimension": case["name"],
            "scenario": case["name"],
            "task_mode": "python-function-implementation",
            "locale": "en",
            "language": "english",
            "prompt": case["prompt"],
            "text": "Category: python-functions\\nPrompt: " + case["prompt"] + "\\nExpected approach: " + case["solution"] + "\\nExpected result: " + case["expected"],
            "solution": case["solution"],
            "expected_answer": case["expected"],
            "explanation": "A correct implementation must satisfy the stated contract, reject invalid inputs safely, and include tests for boundary and non-mutation behavior.",
            "source": SOURCE,
            "source_type": "project-authored-synthetic",
            "license": "CC0-1.0",
            "generator_version": "1.0.0-python-functions-minimum"
        })
    if len(rows) != 5 or len({row["task_id"] for row in rows}) != 5:
        raise ValueError("Expected exactly five unique Python Functions examples")
    return rows

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = build_seed_bank()
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\\n" for row in rows), encoding="utf-8")
    print(json.dumps({"generated": len(rows), "category": "python-functions"}, ensure_ascii=False))

if __name__ == "__main__":
    main()
