"""Generate a bounded batch of 6,537 original Python Functions curriculum examples.

Examples are project-authored candidate prompts with explicit contracts, edge cases,
test obligations, complexity analysis, and safe input/mutation requirements. They are
not executable model solutions and must pass the repository's dataset/quality audits.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO original Python Functions curriculum"
VERSION = "1.0.0-python-functions-quality-6537"
TARGET = 6_537

DOMAINS = [
    ("collections", "lists, tuples, sets, and mappings", "preserve stable order where promised; define duplicate handling; avoid accidental aliasing"),
    ("strings", "Unicode text and token spans", "preserve code points; define normalization; handle empty and combining-character inputs"),
    ("numbers", "integers, decimals, and finite floats", "reject booleans when numeric values are required; define overflow, precision, and rounding"),
    ("dates", "timezone-aware date and time values", "reject ambiguous or naive timestamps; define exact interval boundaries and daylight-saving behavior"),
    ("files", "relative paths and streamed file records", "enforce configured-root boundaries; bound memory; handle malformed records with line context"),
    ("json", "nested JSON-compatible values", "validate key and value types; preserve explicit null and false; reject unsupported values predictably"),
    ("csv", "tabular rows and export options", "validate row widths; preserve column order; quote delimiters and embedded newlines correctly"),
    ("http", "request parameters and response metadata", "validate untrusted input; normalize header names; reject CR/LF injection and unsafe redirects"),
    ("queues", "tasks with identifiers, priorities, and states", "reject duplicate identifiers; make transitions explicit; guarantee deterministic tie-breaking"),
    ("graphs", "vertices and directed edges", "detect cycles; report missing vertices; return deterministic traversal and useful diagnostics"),
    ("cache", "key/value entries with expiry metadata", "inject the clock; define expiry at equality; enforce entry and payload limits"),
    ("config", "nested application settings", "validate schema and allowed values; define override precedence; preserve explicit false and null"),
    ("logs", "structured application log records", "redact secrets recursively; preserve safe diagnostics; never expose raw credentials"),
    ("money", "decimal amounts and currency codes", "use decimal arithmetic; reject mixed currencies; document rounding and quantization"),
    ("pagination", "records with page size and cursor metadata", "require positive limits; keep cursors stable; define empty and terminal pages"),
    ("events", "timestamped event dictionaries", "validate required fields; preserve stable order for ties; do not mutate caller data"),
    ("dependencies", "package and task dependency relations", "detect cycles and missing nodes; produce reproducible ordering; explain conflicts"),
]

OPERATIONS = [
    ("parse", "parse untrusted input into a typed result"),
    ("validate", "return structured findings with stable field paths"),
    ("transform", "return a canonical value without mutating input"),
    ("merge", "combine compatible values using explicit conflict rules"),
    ("filter", "select matching values while preserving documented order"),
    ("group", "group by a validated key with deterministic group order"),
    ("sort", "sort with a stable and explicit tie-breaker"),
    ("serialize", "emit a deterministic and documented representation"),
    ("paginate", "return a bounded page and an unambiguous continuation token"),
    ("compare", "report additions, removals, and changes without side effects"),
    ("aggregate", "compute a result with explicit empty-input and precision rules"),
    ("stream", "process incrementally with bounded memory and clear error recovery"),
    ("deduplicate", "remove equivalent entries while preserving the chosen representative"),
]

TASKS = [
    ("implementation", "Implement the complete function with annotations, docstring, validation, and examples"),
    ("debugging", "Diagnose the supplied failure, explain the root cause, fix it, and add a regression test"),
    ("unit-testing", "Write normal, boundary, invalid-input, and exception-path pytest cases"),
    ("property-testing", "State falsifiable invariants and create deterministic bounded property tests"),
    ("security", "Review trust boundaries, injection, path escape, resource exhaustion, and safe defaults"),
    ("performance", "Analyze time and space complexity and propose a reproducible benchmark"),
    ("refactoring", "Refactor into cohesive helpers while preserving the public contract"),
    ("typing", "Add precise generic annotations and explain runtime validation boundaries"),
    ("documentation", "Document parameters, return values, exceptions, mutation, and complexity"),
    ("unicode", "Test English, Urdu-script, and Roman Urdu values without corrupting text"),
    ("async", "Define cancellation, ordering, concurrency bounds, and cleanup behavior where relevant"),
    ("streaming", "Make processing lazy and memory-bounded without changing semantics"),
    ("compatibility", "Specify supported Python versions and preserve backward-compatible behavior"),
    ("observability", "Add structured diagnostics while redacting sensitive values"),
    ("transaction", "Define all-or-nothing behavior and test rollback after an injected failure"),
    ("code-review", "Produce prioritized findings tied to concrete reproductions and contract clauses"),
    ("teaching", "Explain the algorithm step by step and include a runnable minimal example"),
]

EDGE_CASES = [
    "empty input and a single-item input",
    "duplicate keys or records and stable tie ordering",
    "missing fields versus explicit null and false values",
    "invalid types, booleans in numeric positions, and malformed encodings",
    "minimum and maximum accepted values plus one value outside each boundary",
    "Unicode combining marks, non-Latin text, and mixed-language input",
    "very large input under an explicit resource limit",
    "iterator failure after partial progress and deterministic cleanup",
    "caller-owned nested mutable values and mutation detection",
    "repeated execution with identical input and deterministic output",
    "timezone boundary, daylight-saving transition, or exact expiry equality",
    "hostile strings containing separators, traversal markers, or control characters",
]

def build_examples() -> list[dict]:
    # The Cartesian product is intentionally larger than the requested batch.
    # Stable SHA-256 ordering selects exactly TARGET rows without random sampling.
    candidates = []
    for domain_id, domain, invariants in DOMAINS:
        for operation_id, operation in OPERATIONS:
            for task_id, task in TASKS:
                for edge_index, edge in enumerate(EDGE_CASES):
                    name = f"{operation_id}_{domain_id}"
                    contract = (
                        f"Input domain: {domain}. Operation: {operation}. "
                        f"Required invariants: {invariants}. Required edge condition: {edge}."
                    )
                    prompt = (
                        f"Create or assess a Python function named {name}. {task}. "
                        f"Contract: {contract} Include type hints, explicit errors, and tests. "
                        "Do not mutate caller-owned data unless explicitly specified."
                    )
                    expected = (
                        f"A correct {name} implementation must perform this operation: {operation}. "
                        f"It must uphold: {invariants}. It must explicitly handle: {edge}. "
                        "Evidence must include executable assertions for success and failure paths."
                    )
                    solution = (
                        f"Function contract for {name}: {contract} Deliverable: {task}. "
                        "Specify preconditions, postconditions, side effects, exception behavior, "
                        "and complexity. Include at least one valid example and one rejected-input example. "
                        "Tests must verify the stated invariants rather than merely repeat the prompt."
                    )
                    canonical = "\n".join((domain_id, operation_id, task_id, str(edge_index), prompt, expected))
                    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
                    candidates.append((digest, {
                        "task_id": "vip-python-functions-quality-6537-" + digest[:24],
                        "category": "python-functions",
                        "dimension": name,
                        "scenario": f"{domain_id}:{operation_id}:{edge_index}",
                        "task_mode": f"python-function-{task_id}",
                        "locale": "en",
                        "language": "english",
                        "prompt": prompt,
                        "text": f"Category: python-functions\nPrompt: {prompt}\nContract: {contract}\nExpected result: {expected}",
                        "solution": solution,
                        "expected_answer": expected,
                        "explanation": (
                            "Candidate curriculum item. Quality evidence is the explicit contract, "
                            "edge condition, test obligation, and mutation/error requirements; "
                            "semantic review remains a separate gate."
                        ),
                        "source": SOURCE,
                        "source_type": "project-authored-synthetic",
                        "license": "CC0-1.0",
                        "generator_version": VERSION,
                    }))
    candidates.sort(key=lambda item: item[0])
    rows = [row for _, row in candidates[:TARGET]]
    if len(rows) != TARGET or len({row["task_id"] for row in rows}) != TARGET:
        raise ValueError("Could not produce the exact unique target batch")
    return rows

def main() -> None:
    parser = argparse.ArgumentParser(description="Generate 6,537 original Python Functions examples.")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    rows = build_examples()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    print(json.dumps({
        "generated": len(rows), "minimum": TARGET, "maximum_requested": 2_200_900_000,
        "domains": len(DOMAINS), "operations": len(OPERATIONS), "task_modes": len(TASKS),
        "edge_case_families": len(EDGE_CASES), "category": "python-functions",
    }))

if __name__ == "__main__":
    main()
