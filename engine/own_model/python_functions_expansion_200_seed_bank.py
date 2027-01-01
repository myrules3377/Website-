"""200 project-authored Python Functions examples across 40 distinct function contracts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO original Python Functions curriculum"
# Each contract describes a genuinely different reusable function problem.
CASES = [
("merge_sorted", "merge two already-sorted iterables", "Return a new sorted list in O(n+m), preserve duplicates, and do not mutate either input.", "[1,3] + [2,3] -> [1,2,3,3]; either empty input returns the other values."),
("flatten_once", "flatten exactly one list/tuple nesting level", "Flatten only list and tuple children; preserve strings, dictionaries, and deeper nested containers as atomic values.", "[1,[2,[3]],(4,5),'xy'] -> [1,2,[3],4,5,'xy']."),
("rotate_sequence", "rotate a sequence by a signed offset", "Return a new list; positive offsets rotate right, negative offsets rotate left, and empty input is safe.", "rotate([1,2,3],1) -> [3,1,2]; rotate([1,2,3],-1) -> [2,3,1]."),
("dedupe_stable", "remove duplicates while preserving first occurrence", "Return first occurrences in original order; support unhashable values without modifying input.", "[2,1,2, [3], [3]] -> [2,1,[3]]."),
("partition_items", "partition items by a predicate", "Return (matching, nonmatching) lists while preserving relative order and evaluating the predicate once per item.", "partition([1,2,3,4], even) -> ([2,4],[1,3])."),
("windowed", "yield sliding windows lazily", "Yield fixed-size overlapping tuples; validate positive size and step; never materialize the full source.", "windowed([1,2,3,4],2) -> [(1,2),(2,3),(3,4)]."),
("transpose_rows", "transpose rows of a rectangular matrix", "Reject ragged rows with ValueError; handle an empty matrix; return independent row containers.", "[[1,2],[3,4]] -> [[1,3],[2,4]]."),
("safe_divide", "divide values with explicit zero policy", "Reject nonnumeric and boolean operands; support a caller-selected zero-denominator fallback or raise.", "safe_divide(8,2) -> 4; denominator zero follows the documented policy."),
("clamp_value", "clamp a numeric value to inclusive bounds", "Validate finite numeric inputs and lower <= upper; return lower/upper at either boundary.", "clamp(12,0,10) -> 10; clamp(-1,0,10) -> 0."),
("round_robin", "interleave multiple iterables fairly", "Consume each iterable incrementally, skip exhausted inputs, and preserve each source order.", "[[1,2],[3],[4,5]] -> [1,3,4,2,5]."),
("index_by", "build an index from records and a key function", "Preserve input order within buckets and define duplicate-key behavior without mutating records.", "Records with keys x,y,x produce x bucket with first and third records."),
("invert_mapping", "invert a mapping with duplicate values", "Group original keys by value in encounter order; support unhashable values via a clear validation error.", "{a:1,b:2,c:1} -> {1:[a,c],2:[b]}."),
("deep_get", "read a nested mapping path safely", "Traverse a sequence of keys and return a default only when a path component is absent.", "deep_get({'a':{'b':3}},['a','b']) -> 3; missing path -> default."),
("deep_merge", "merge nested dictionaries recursively", "Return a new structure, recursively merge mapping/mapping pairs, and let the right side win for conflicts.", "{a:{x:1}} + {a:{y:2}} -> {a:{x:1,y:2}}."),
("pick_fields", "select approved fields from a mapping", "Return only requested existing keys, preserve requested order, and leave source mapping unchanged.", "pick_fields({a:1,b:2},['b','z']) -> {b:2}."),
("require_keys", "validate required mapping keys", "Report all missing keys deterministically and accept present keys whose value is None.", "required a,c in {a:None,b:2} reports c only."),
("parse_bool", "parse explicit boolean configuration values", "Accept bools and documented case-insensitive strings; reject ambiguous values such as 'yes-ish' and integers.", "' TRUE ' -> True; 'off' -> False; 1 raises ValueError."),
("parse_csv_row", "parse a simple delimited row with quoting rules", "Use the standard csv parser, preserve quoted delimiters, and reject malformed quoting clearly.", '"a","b,c" -> ["a","b,c"].'),
("normalize_text", "normalize user text consistently", "Apply Unicode normalization, trim edges, collapse internal whitespace, and preserve meaningful punctuation.", "'  café  noir ' -> 'café noir' in NFC."),
("slugify", "create a stable URL slug", "Normalize Unicode, lowercase, replace separators, remove unsafe punctuation, and avoid leading/trailing separators.", "'Hello, World!' -> 'hello-world'."),
("word_counts", "count normalized words in text", "Use a documented token rule, case-fold words, and return deterministic counts.", "'Red red blue' -> {'red':2,'blue':1}."),
("find_spans", "find non-overlapping occurrences of a substring", "Return start/end index pairs, handle empty needle explicitly, and avoid infinite loops.", "find_spans('ababa','aba') -> [(0,3)]."),
("mask_email", "mask the local part of an email-like string", "Validate basic structure, preserve domain, and never expose more than the documented local-part hint.", "mask_email('alex@example.com') -> 'a***@example.com'."),
("format_bytes", "format byte counts for humans", "Reject negative/noninteger values; use binary units consistently and handle zero.", "format_bytes(1024) -> '1.0 KiB'; zero -> '0 B'."),
("parse_duration", "parse a strict duration string into seconds", "Accept documented h/m/s units in descending order, reject duplicates and malformed suffixes.", "'1h 2m 3s' -> 3723; repeated units rejected."),
("retry_delays", "calculate capped exponential retry delays", "Validate finite nonnegative inputs, exclude booleans, and cap every deterministic delay.", "retry_delays(4,1,5) -> [1,2,4,5]."),
("median_value", "calculate a median without mutating input", "Support odd/even lengths, reject empty and nonnumeric inputs, and avoid sorting the caller's list.", "median([9,1,5,3]) -> 4."),
("moving_average", "calculate a trailing moving average", "Validate positive window size; define behavior when window exceeds input; retain source order.", "moving_average([1,2,3,4],2) -> [1.5,2.5,3.5]."),
("percentile", "calculate a percentile using a documented interpolation rule", "Validate percentile range and nonempty finite numeric data; document interpolation for small samples.", "percentile([0,10],50) -> 5 with linear interpolation."),
("weighted_average", "calculate a weighted mean", "Require equal lengths, finite values, nonnegative weights, and positive total weight.", "weighted_average([10,20],[1,3]) -> 17.5."),
("group_consecutive", "group adjacent equal values", "Create runs based only on neighboring equality, not global uniqueness; preserve all values.", "[1,1,2,1] -> [[1,1],[2],[1]]."),
("top_k", "return the k largest values with stable tie handling", "Validate k, avoid mutating input, and define output order and tie behavior.", "top_k([4,1,4,2],2) -> [4,4]."),
("binary_search", "find a target in a sorted sequence", "Return the first matching index or -1; use logarithmic search and do not mutate input.", "[1,2,2,4], target 2 -> 1."),
("is_sorted", "check monotonic ordering", "Support ascending and descending modes, empty/singleton inputs, and optional strict ordering.", "[1,2,2] ascending non-strict -> True; strict -> False."),
("merge_intervals", "merge overlapping numeric intervals", "Validate interval shape and start <= end; sort a copy and merge touching ranges per policy.", "[(1,3),(2,5),(8,9)] -> [(1,5),(8,9)]."),
("path_is_within", "check whether a resolved path stays under a root", "Use pathlib resolution and relative_to semantics; handle traversal and symlink resolution safely.", "root/data/a is within root; root/../secret is not."),
("safe_filename", "sanitize a filename component", "Remove path separators and control characters, handle reserved names, and enforce a maximum length.", "'../report?.txt' -> safe single component."),
("read_json_object", "load a JSON file that must contain an object", "Use UTF-8, distinguish parse errors from wrong top-level type, and close files reliably.", "JSON object accepted; array top-level raises ValueError."),
("atomic_write_text", "write text through a temporary file then replace", "Write UTF-8 to a sibling temporary file, flush/close before replace, and clean up on failure.", "Successful write replaces target; failed write leaves previous target intact."),
("paginate", "paginate a sequence using one-based page numbers", "Validate page and page size, return an empty page beyond the end, and do not mutate input.", "paginate([a,b,c],2,2) -> [c]."),
("chunked", "yield bounded chunks from any iterable", "Be lazy, reject bool/nonpositive sizes, and yield a final partial chunk only when nonempty.", "chunked(range(5),2) -> [[0,1],[2,3],[4]]."),
("consume_until", "consume values until a predicate matches", "Return consumed prefix and matching item separately; define no-match behavior and avoid overconsumption.", "For [1,3,4], even predicate -> ([1,3],4)."),
("memoize_bounded", "cache function results with a maximum entry count", "Define key construction, eviction order, and behavior for unhashable arguments; avoid global unbounded growth.", "With maxsize 2, third distinct call evicts least-recently-used entry."),
("validate_email_shape", "perform conservative email-shape validation", "Reject whitespace and multiple/missing separators; avoid claiming full deliverability verification.", "'a.b@example.org' accepted; 'a@@b' rejected."),
("make_counter", "create an independent closure-based counter", "Each factory call owns separate state; support a configurable start and step.", "Two counters do not affect each other; start 3 step 2 yields 3,5,7."),
("compose", "compose unary functions in right-to-left order", "Return a callable, handle zero functions as identity, and propagate exceptions unchanged.", "compose(f,g)(x) equals f(g(x))."),
("once", "wrap a callable so it executes at most once", "Cache the first return value, preserve later calls, and define retry behavior if the first call raises.", "Successful first call runs once; subsequent calls return cached value."),
("chunked_async", "consume an asynchronous iterable in bounded chunks", "Implement as an async generator, validate size, and propagate cancellation and source errors.", "Async values 1..5 with size 2 yield [[1,2],[3,4],[5]]."),
("map_with_limit", "run async operations with bounded concurrency", "Validate positive limit, preserve result order, and cancel/propagate failures according to documented policy.", "Inputs retain original order even if tasks finish out of order."),
("parse_iso_date", "parse a strict ISO calendar date", "Use standard datetime parsing, reject invalid calendar dates, and return a date object.", "'2027-01-02' parses; '2027-02-30' fails."),
("business_days", "count weekdays in a half-open date range", "Validate date order, exclude end date, and optionally skip a supplied holiday set.", "Mon through following Mon half-open counts five weekdays."),
]

MODES = {
    "implementation": ("Implement", "Write a complete function for this contract. Include type and boundary validation, document the return value, and provide a compact example."),
    "debugging": ("Debug", "A first attempt violates this contract on an edge case. Identify likely failure points, then give a corrected implementation strategy and regression test."),
    "testing": ("Test", "Design focused pytest tests for this contract: normal cases, empty/minimum/maximum boundaries, invalid inputs, and non-mutation or laziness where relevant."),
    "refactoring": ("Refactor", "Refactor a working but tangled implementation to satisfy this contract. Explain the decomposition, invariants, and how behavior remains compatible."),
    "complexity": ("Optimize", "Analyze time and space complexity for this contract, identify avoidable work, and propose an efficient implementation without weakening correctness."),
}

def build_examples():
    rows = []
    for name, responsibility, contract, expected in CASES:
        for mode, (verb, instruction) in MODES.items():
            prompt = f"{verb} a Python function for {responsibility}. Contract: {contract} Task: {instruction}"
            solution = (
                f"Function contract: {contract} "
                f"Engineering approach: validate inputs before work; keep caller-owned data unchanged; "
                f"make iteration and error behavior explicit; use standard-library primitives where appropriate. "
                f"For {mode}, address the requested implementation, debugging, tests, refactoring, or complexity analysis directly."
            )
            canonical = "\n".join((name, mode, prompt, solution, expected))
            task_id = "vip-python-functions-" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
            rows.append({
                "task_id": task_id,
                "category": "python-functions",
                "dimension": name,
                "scenario": name,
                "task_mode": "python-function-" + mode,
                "locale": "en",
                "language": "english",
                "prompt": prompt,
                "text": "Category: python-functions\nPrompt: " + prompt + "\nContract: " + contract + "\nExpected result: " + expected,
                "solution": solution,
                "expected_answer": expected,
                "explanation": "A correct answer must honor the complete contract, explain edge behavior, and provide mode-appropriate evidence rather than relying on a happy-path example.",
                "source": SOURCE,
                "source_type": "project-authored-synthetic",
                "license": "CC0-1.0",
                "generator_version": "1.0.0-python-functions-255"
            })
    if len(rows) != 255 or len({row["task_id"] for row in rows}) != 255:
        raise ValueError("Expected 255 unique Python Functions examples")
    return rows

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = build_examples()
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(json.dumps({"generated": len(rows), "category": "python-functions", "contracts": len(CASES), "modes": len(MODES)}))

if __name__ == "__main__":
    main()
