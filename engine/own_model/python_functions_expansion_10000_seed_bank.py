"""Generate 10,000 new, contract-specific Python Functions examples.

The corpus is deterministic and project-authored. Each row combines one of 250
concrete data contracts with one of 40 distinct engineering task modes.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO original Python Functions curriculum"
VERSION = "1.0.0-python-functions-10000"

DOMAINS = [
    ("csv_rows", "CSV rows", "rows of string-keyed records", "preserve column order, distinguish missing cells from empty strings, and reject malformed row widths", "normalizing [{'Name':' Ada ','Age':'7'}] trims surrounding whitespace without changing column order"),
    ("json_config", "JSON configuration", "nested JSON-compatible mappings", "preserve explicit null values, reject non-string keys, and report conflicting overrides", "merging {'ui':{'theme':'dark'}} with {'ui':{'font':'large'}} preserves both nested keys"),
    ("file_paths", "file paths", "relative filesystem path strings", "reject traversal outside the configured root and normalize separators without touching the filesystem", "normalizing 'assets\\icons\\app.svg' yields a stable relative POSIX path"),
    ("url_queries", "URL query parameters", "query-string key/value pairs", "preserve repeated keys, decode percent escapes once, and never treat plus and space ambiguously", "parsing 'tag=a&tag=b' retains both tag values in order"),
    ("time_ranges", "time ranges", "timezone-aware start and end datetimes", "reject naive timestamps, require start before end, and define half-open interval boundaries", "adjacent ranges [a,b) and [b,c) do not overlap"),
    ("event_records", "event records", "timestamped event dictionaries", "validate required fields, preserve stable ordering for equal timestamps, and avoid mutating input", "sorting events keeps original order when timestamps are equal"),
    ("task_queue", "task queue entries", "tasks with identifiers, priorities, and states", "keep ordering deterministic, reject duplicate identifiers, and make state transitions explicit", "claiming a queued task changes only that task to running"),
    ("cache_entries", "cache entries", "key/value entries with expiry metadata", "use an injected clock, define expiry at the exact boundary, and bound stored entries", "an entry expires when now is greater than or equal to expires_at"),
    ("api_envelopes", "API response envelopes", "status, headers, and payload mappings", "validate status ranges, normalize header names case-insensitively, and avoid leaking payload secrets", "header lookup treats Content-Type and content-type as the same key"),
    ("log_records", "application log records", "structured log dictionaries", "redact configured sensitive keys recursively and preserve non-sensitive values", "redacting {'user':'A','token':'x'} hides token but preserves user"),
    ("user_preferences", "user preferences", "typed preference mappings", "apply defaults only to absent keys, validate allowed values, and preserve explicit false", "an explicit notifications=false value is not replaced by the default"),
    ("numeric_series", "numeric series", "finite numeric samples", "reject booleans, NaN, and infinity; define empty-input behavior; and avoid lossy coercion", "mean([2,4]) is 3 and mean([]) raises the documented exception"),
    ("text_tokens", "text tokens", "Unicode strings and token spans", "preserve Unicode code points, validate span bounds, and never split a code point", "a span over Urdu text slices the original string without corrupting it"),
    ("table_pages", "table pages", "records with page size and cursor metadata", "enforce positive page sizes, stable cursors, and deterministic empty-page behavior", "page size zero is rejected and the final page has no next cursor"),
    ("tree_nodes", "tree nodes", "nodes with identifiers and child references", "detect cycles, reject duplicate identifiers, and preserve deterministic traversal order", "depth-first traversal visits each reachable node once"),
    ("dependency_graph", "dependency graphs", "directed dependency edges", "detect cycles, report missing vertices, and return a stable topological order", "a graph A->B->C returns A before B before C"),
    ("inventory_items", "inventory items", "SKU, quantity, and location records", "reject negative quantities, merge only matching SKU/location pairs, and preserve integer counts", "two matching stock rows combine quantities without merging different locations"),
    ("money_values", "money values", "decimal amounts with currency codes", "use Decimal arithmetic, reject mixed currencies unless explicitly converted, and define rounding", "adding USD amounts does not silently combine with EUR"),
    ("email_messages", "email message metadata", "sender, recipients, subject, and headers", "normalize addresses safely, deduplicate recipients stably, and preserve display names", "duplicate recipient addresses are removed without reordering remaining recipients"),
    ("markdown_blocks", "Markdown blocks", "typed text blocks with source offsets", "validate offsets, preserve code fences, and avoid interpreting raw code as markup", "extracting a fenced Python block leaves its source content unchanged"),
    ("csv_exports", "CSV export options", "records, delimiter, and quoting policy", "validate one-character delimiters, quote embedded delimiters, and emit stable newlines", "a field containing a comma is quoted in the output"),
    ("jsonl_streams", "JSONL streams", "iterables of JSON-compatible records", "process lazily, report line numbers for malformed JSON, and bound individual record size", "a malformed third line reports line number three without loading the whole stream"),
    ("http_headers", "HTTP header mappings", "header name/value pairs", "reject newline injection, compare names case-insensitively, and preserve multiple values where required", "a header value containing CR or LF is rejected"),
    ("feature_rules", "feature rules", "named boolean rules and evaluation context", "define missing-context behavior, avoid eval, and make precedence explicit", "a missing rule input returns the documented default rather than executing text"),
    ("retry_schedules", "retry schedules", "attempt counts and delay policies", "bound exponential growth, reject invalid numeric values, and support deterministic injected jitter", "a capped retry schedule never exceeds its configured maximum"),
]

OPERATIONS = [
    ("normalize", "normalize", "return a canonical representation without mutating the input"),
    ("validate", "validate", "return structured validation findings with stable field paths"),
    ("merge", "merge", "combine compatible inputs using the documented conflict precedence"),
    ("filter", "filter", "select matching records while preserving stable input order"),
    ("sort", "sort", "sort deterministically with an explicit tie-breaking rule"),
    ("group", "group", "group records by a validated key and preserve first-seen group order"),
    ("serialize", "serialize", "serialize to a documented deterministic representation"),
    ("deserialize", "deserialize", "parse input safely and report malformed data with useful context"),
    ("paginate", "paginate", "return a bounded page and an unambiguous continuation marker"),
    ("diff", "diff", "report additions, removals, and changes without mutating either input"),
]

MODES = [
    ("implementation", "Implement", "write a complete Python function with type hints, validation, docstring, and a runnable example"),
    ("debugging", "Debug", "diagnose a concrete failure mode, fix its root cause, and add a regression test"),
    ("unit-tests", "Test", "write pytest cases for normal, boundary, invalid, and failure behavior"),
    ("property-tests", "Property-test", "define falsifiable invariants and bounded reproducible property-based tests"),
    ("refactoring", "Refactor", "preserve the contract while improving decomposition, naming, and maintainability"),
    ("typing", "Add typing", "specify precise annotations, generics, and runtime validation boundaries"),
    ("documentation", "Document", "write a complete docstring covering parameters, returns, exceptions, mutation, and complexity"),
    ("complexity", "Analyze complexity", "derive time and space complexity and identify worst-case inputs"),
    ("performance", "Optimize", "propose a measurable optimization and a fair repeatable benchmark"),
    ("edge-cases", "Handle edge cases", "cover empty, singleton, duplicate, boundary, malformed, and adversarial inputs"),
    ("security-review", "Review security", "inspect trust boundaries, injection risks, resource bounds, and safe defaults"),
    ("compatibility", "Check compatibility", "define supported Python versions and preserve public API behavior"),
    ("async-design", "Design async behavior", "specify cancellation, ordering, concurrency limits, and cleanup where applicable"),
    ("streaming", "Make streaming", "keep processing lazy and memory-bounded without changing output semantics"),
    ("error-contract", "Specify errors", "define precise exception types, messages, chaining, and invalid-input behavior"),
    ("benchmark-design", "Design benchmark", "choose representative inputs, warmups, repetitions, and environment reporting"),
    ("code-review", "Review implementation", "produce prioritized findings tied to reproducible cases and contract clauses"),
    ("integration", "Integrate module", "define imports, interfaces, error propagation, and local integration tests"),
    ("unicode", "Check Unicode", "verify Unicode-safe behavior for English, Urdu script, and Roman Urdu data"),
    ("self-verification", "Self-verify", "provide independent assertions and distinguish executed tests from proposed tests"),
    ("mutation-safety", "Check mutation safety", "prove whether inputs are mutated and add tests for nested mutable values"),
    ("determinism", "Check determinism", "ensure identical inputs produce identical outputs independent of hash randomization"),
    ("memory-bounds", "Bound memory", "state and enforce limits for input size, output size, and intermediate storage"),
    ("stream-errors", "Handle stream errors", "define behavior for interrupted iterators and malformed records mid-stream"),
    ("serialization-roundtrip", "Test round trips", "test encode/decode round trips and explicitly document lossy conversions"),
    ("fuzzing", "Design fuzz tests", "create bounded fuzz cases for malformed types, unusual Unicode, and boundary lengths"),
    ("api-design", "Review API design", "make parameter defaults, return shapes, and compatibility guarantees explicit"),
    ("observability", "Add observability", "design structured diagnostics without exposing sensitive values"),
    ("logging", "Add safe logging", "log actionable metadata while redacting sensitive fields and avoiding duplicate handlers"),
    ("configuration", "Make configurable", "expose validated options with safe defaults and predictable precedence"),
    ("transactionality", "Ensure atomicity", "define all-or-nothing behavior and test rollback on failure"),
    ("concurrency", "Review concurrency", "identify shared-state hazards and define safe synchronization boundaries"),
    ("resource-cleanup", "Check cleanup", "ensure resources are released on success, exceptions, and cancellation"),
    ("migration", "Plan migration", "define a backward-compatible migration with validation and rollback criteria"),
    ("regression", "Prevent regression", "turn the contract into focused regression tests with minimal fixtures"),
    ("example-design", "Create examples", "provide three realistic examples including one invalid-input example"),
    ("teaching", "Explain clearly", "explain the algorithm step by step in accessible language without weakening correctness"),
    ("failure-analysis", "Analyze failures", "classify expected failures, unexpected failures, and recovery behavior"),
    ("interface-contract", "Specify interface", "document preconditions, postconditions, invariants, and side effects"),
    ("boundary-proof", "Prove boundaries", "reason about exact inclusive/exclusive boundaries with executable assertions"),
    ("release-readiness", "Assess readiness", "provide a release checklist covering correctness, compatibility, security, and tests"),
]

def _contract_rows():
    rows = []
    for domain, label, input_shape, invariants, example in DOMAINS:
        for operation, verb, goal in OPERATIONS:
            name = f"{operation}_{domain}"
            objective = f"{verb} {label.lower()}"
            contract = (
                f"Input: {input_shape}. Required behavior: {goal}. "
                f"Domain invariants: {invariants}. Example: {example}."
            )
            expected = (
                f"{name} must {goal}; it must also satisfy these domain invariants: "
                f"{invariants}. The example behavior is: {example}."
            )
            rows.append((name, objective, contract, expected))
    if len(rows) != 250:
        raise ValueError(f"Expected 250 distinct contracts, got {len(rows)}")
    return rows

def build_examples():
    rows = []
    for name, objective, contract, expected in _contract_rows():
        for mode, verb, instruction in MODES:
            prompt = (
                f"{verb} a Python function named {name} to {objective}. "
                f"Contract: {contract} Task: {instruction}. "
                "Include type hints, deterministic behavior, and tests appropriate to the task."
            )
            solution = (
                f"Function: {name}. Objective: {objective}. Contract: {contract} "
                f"Required outcome: {expected} Task-specific deliverable: {instruction}. "
                "Reject invalid inputs explicitly; do not mutate caller-owned data unless the contract says so; "
                "include normal, boundary, and failure tests."
            )
            canonical = "\n".join((name, mode, prompt, solution, expected))
            task_id = "vip-python-functions-10000-" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:24]
            rows.append({
                "task_id": task_id,
                "category": "python-functions",
                "dimension": name,
                "scenario": name,
                "task_mode": f"python-function-{mode}",
                "locale": "en",
                "language": "english",
                "prompt": prompt,
                "text": f"Category: python-functions\nPrompt: {prompt}\nContract: {contract}\nExpected result: {expected}",
                "solution": solution,
                "expected_answer": expected,
                "explanation": f"A correct {mode} response must satisfy the explicit {name} contract and provide task-appropriate evidence.",
                "source": SOURCE,
                "source_type": "project-authored-synthetic",
                "license": "CC0-1.0",
                "generator_version": VERSION,
            })
    if len(rows) != 10_000:
        raise ValueError(f"Expected 10,000 examples, got {len(rows)}")
    ids = [row["task_id"] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate task IDs generated")
    return rows

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Generate 10,000 original Python Functions examples.")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = build_examples()
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(json.dumps({"generated": len(rows), "contracts": len(DOMAINS) * len(OPERATIONS),
                      "domains": len(DOMAINS), "operations": len(OPERATIONS),
                      "modes": len(MODES), "category": "python-functions"}, ensure_ascii=False))

if __name__ == "__main__":
    main()
