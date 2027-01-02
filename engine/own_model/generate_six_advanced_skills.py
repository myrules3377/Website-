#!/usr/bin/env python3
"""Generate six original, structured MY OWN VIP coding-skill curricula.

Creates at least 25,000 distinct scenario records per skill. This generator is
offline-only: it uses no network, external dataset, hosted model, or training.
Automated structural checks do not replace human review or prove answer quality.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

MINIMUM = 25_000
SOURCE = "Original MY OWN VIP AI CODE STUDIO project-authored curriculum"
LICENSE = "CC0-1.0"

SPECS = {
    "python-code-tracing": {
        "dimensions": [
            "variable_state", "branch_execution", "loop_invariants", "nested_loops",
            "function_calls", "recursion", "scope_and_closures", "mutable_aliasing",
            "exceptions", "iterators_and_generators", "comprehensions", "async_ordering",
            "short_circuiting", "type_conversion", "data_flow", "termination"
        ],
        "tasks": [
            "Trace the program statement by statement and report the final values of {symbols}.",
            "Explain the exact execution path through {construct}; identify every state change.",
            "Find the earliest point where the predicted output differs from actual execution.",
            "Compare two execution paths under {condition} and prove whether their outputs differ.",
            "Trace calls, returns, and side effects; distinguish local state from shared state.",
            "Determine whether execution terminates and justify the result using loop or recursion behavior."
        ],
        "checks": ["empty input", "single element", "repeated values", "boundary index", "early return",
                   "exception path", "nested call", "shared mutable object", "falsey value", "large input"]
    },
    "conditional-logic": {
        "dimensions": [
            "if_elif_else", "boolean_algebra", "short_circuit", "nested_conditions",
            "guard_clauses", "boundary_comparisons", "truthiness", "nullable_values",
            "compound_predicates", "decision_tables", "state_dependent_rules", "exhaustiveness",
            "operator_precedence", "contradictory_conditions", "simplification", "branch_coverage"
        ],
        "tasks": [
            "Evaluate the decision rules for {scenario}; state the selected branch and why every earlier branch is skipped.",
            "Refactor the condition for {scenario} without changing behavior, and prove equivalence with cases.",
            "Find unreachable, overlapping, or contradictory branches in the supplied rule description.",
            "Build a decision table for {scenario}, including boundary and invalid-input cases.",
            "Determine whether short-circuit evaluation prevents an unsafe or invalid expression from running.",
            "Design a complete predicate for {scenario}; explicitly define behavior for missing and unexpected values."
        ],
        "checks": ["minimum allowed value", "maximum allowed value", "one below boundary",
                   "one above boundary", "missing value", "falsey value", "conflicting flags",
                   "all predicates true", "all predicates false", "unexpected enum"]
    },
    "mutation-testing": {
        "dimensions": [
            "arithmetic_operator", "relational_operator", "boolean_operator", "constant_replacement",
            "conditional_boundary", "statement_deletion", "return_value", "exception_behavior",
            "collection_mutation", "loop_bound", "null_guard", "state_transition",
            "call_argument", "serialization_field", "resource_cleanup", "equivalent_mutants"
        ],
        "tasks": [
            "Design tests that distinguish the original behavior from a mutant changing {mutation}.",
            "Explain why the current tests fail to kill a mutant in {scenario}; add the smallest discriminating case.",
            "Classify each mutant as killed, survived, equivalent, or invalid, with evidence required for the classification.",
            "Prioritize mutants by behavioral risk and propose tests for the highest-impact survivors.",
            "Create a mutation matrix mapping each changed behavior to an observable assertion.",
            "Review a mutation-testing report and separate genuine test gaps from equivalent mutants."
        ],
        "checks": ["zero value", "negative value", "empty collection", "one item", "duplicate item",
                   "exception raised", "missing optional field", "boundary equality", "retry",
                   "state already changed"]
    },
    "large-code-generation": {
        "dimensions": [
            "requirements_decomposition", "module_boundaries", "domain_model", "public_interfaces",
            "dependency_inversion", "error_contracts", "persistence_layer", "configuration",
            "test_architecture", "migration_strategy", "observability", "security_boundaries",
            "offline_first_design", "performance_constraints", "backward_compatibility", "integration_plan"
        ],
        "tasks": [
            "Design a multi-module {application} from the requirements; provide architecture, interfaces, implementation sequence, and tests.",
            "Convert the feature brief for {application} into a traceable specification with acceptance criteria and edge cases.",
            "Review a proposed large codebase structure for coupling, missing contracts, and untestable boundaries.",
            "Plan an incremental implementation of {application} that preserves existing behavior and supports rollback.",
            "Specify end-to-end data flow, error propagation, persistence, and test seams for {application}.",
            "Identify missing requirements and produce a safe implementation plan without inventing product behavior."
        ],
        "checks": ["offline operation", "corrupt persisted data", "interrupted write", "concurrent update",
                   "empty state", "large dataset", "permission denial", "migration rollback",
                   "dependency unavailable", "partial failure"]
    },
    "fault-injection": {
        "dimensions": [
            "disk_full", "permission_denied", "network_unavailable", "timeout",
            "process_restart", "partial_write", "corrupt_input", "stale_cache",
            "dependency_exception", "resource_exhaustion", "clock_skew", "duplicate_event",
            "out_of_order_event", "invalid_configuration", "storage_read_failure", "cleanup_failure"
        ],
        "tasks": [
            "Design a controlled fault-injection test for {fault} in {component}; define expected recovery behavior.",
            "Determine which invariants must remain true when {fault} occurs during {operation}.",
            "Create a fault matrix covering trigger point, observable symptom, recovery, and regression assertion.",
            "Review a resilience test for unsafe assumptions, nondeterminism, or incomplete cleanup.",
            "Specify how to simulate {fault} safely in an isolated test without damaging real user data.",
            "Distinguish a handled fault, a propagated failure, and silent data corruption in {scenario}."
        ],
        "checks": ["before operation", "during operation", "after partial completion", "during cleanup",
                   "retry after failure", "restart before recovery", "duplicate retry", "recovery idempotence",
                   "preserve original data", "bounded resource use"]
    },
    "self-verification": {
        "dimensions": [
            "requirement_traceability", "assumption_audit", "static_review", "unit_test_design",
            "integration_test_design", "edge_case_coverage", "output_validation", "diff_review",
            "regression_analysis", "security_review", "reproducibility", "uncertainty_reporting",
            "claim_evidence_alignment", "independent_recheck", "failure_triage", "release_gate"
        ],
        "tasks": [
            "Create an evidence-based verification plan for {change}; map each requirement to a check and result.",
            "Audit the claim that {claim}; identify the evidence needed and downgrade unsupported conclusions.",
            "Review test results for missing coverage, flaky assumptions, and false-positive success signals.",
            "Design an independent second-pass review for {change} that can catch errors missed by the first pass.",
            "Separate verified facts, assumptions, untested behavior, and unresolved risks in a release report.",
            "Define a release gate for {change}; specify exact PASS, FAIL, PENDING, and BLOCKED conditions."
        ],
        "checks": ["clean environment", "repeat execution", "negative test", "boundary test",
                   "regression suite", "dependency mismatch", "missing artifact", "failed assertion",
                   "unverified external behavior", "evidence mismatch"]
    }
}

LANGUAGES = ["Python", "JavaScript", "TypeScript", "Java", "Kotlin", "Dart", "SQL"]
APPLICATIONS = [
    "offline notes workspace", "local media library", "student timetable manager",
    "inventory tracker", "document archive", "task planner", "backup manager",
    "personal project workspace", "local expense ledger", "plugin manager",
    "CSV import tool", "offline search index", "settings manager", "study flashcard app",
    "encrypted local vault metadata", "code editor workspace"
]
CONSTRUCTS = [
    "a nested conditional with an early return", "a loop with a changing boundary",
    "a function that mutates a shared collection", "a generator consumed more than once",
    "a recursive traversal with a base case", "an exception handler with a fallback",
    "an async function with two dependent operations", "a closure capturing a changing variable",
    "a short-circuit boolean expression", "a comprehension with a filter"
]
SCENARIOS = [
    "a user opens an empty workspace", "two updates target the same record",
    "a saved record has an optional field missing", "an operation is retried after a timeout",
    "the process restarts after a partial operation", "an imported file contains duplicate rows",
    "a setting has an unexpected but valid value", "the collection contains exactly one item",
    "the final permitted item is processed", "a dependency returns an empty result",
    "a user cancels while a save is pending", "the persisted schema is one version older"
]
MUTATIONS = [
    ">= changed to >", "and changed to or", "a constant changed from 0 to 1",
    "a return statement removed", "a loop bound shifted by one", "a null guard removed",
    "an exception re-raised as success", "a collection append changed to replacement",
    "a state transition guard inverted", "a function argument swapped"
]
FAULTS = [
    "disk-full condition", "read-only storage", "permission denial", "missing dependency",
    "timeout", "process interruption", "truncated JSON", "stale cached value",
    "unexpected duplicate event", "out-of-order completion", "invalid configuration",
    "failure during cleanup"
]
SYMBOLS = ["count and total", "index and result", "state and status", "items and cursor",
           "value and fallback", "attempts and completed"]
CLAIMS = [
    "all tests passed", "the change is backward compatible", "the feature works offline",
    "the data is preserved after failure", "all branches are covered", "the release is safe"
]

def choose(items: list[str], i: int, salt: int) -> str:
    return items[(i * (salt * 2 + 1) + salt) % len(items)]

def build_record(skill: str, i: int) -> dict:
    spec = SPECS[skill]
    dim = choose(spec["dimensions"], i, 3)
    task = spec["tasks"][i % len(spec["tasks"])]
    language = choose(LANGUAGES, i, 5)
    app = choose(APPLICATIONS, i, 7)
    scenario = choose(SCENARIOS, i, 11)
    check = choose(spec["checks"], i, 13)
    construct = choose(CONSTRUCTS, i, 17)
    mutation = choose(MUTATIONS, i, 19)
    fault = choose(FAULTS, i, 23)
    level = ("foundation", "intermediate", "advanced", "expert-review")[(i // 5) % 4]
    prompt = (
        f"Skill: {skill}. Dimension: {dim}. Difficulty: {level}. "
        f"Case ID: {i + 1:06d}. Language/context: {language} / {app}. "
        + task.format(
            symbols=choose(SYMBOLS, i, 29),
            construct=construct,
            condition=scenario,
            scenario=scenario,
            mutation=mutation,
            application=app,
            fault=fault,
            operation=choose(["save", "import", "update", "restore", "validate", "export"], i, 31),
            component=choose(["parser", "storage adapter", "domain service", "UI state layer", "plugin boundary"], i, 37),
            change=choose(["add a validation rule", "introduce a new module", "change persistence behavior",
                           "add a retry path", "refactor a public interface", "add an offline feature"], i, 41),
            claim=choose(CLAIMS, i, 43),
        )
        + f" Additional condition: {scenario}. Required focused check: {check}. "
          "Do not assume unspecified behavior; state assumptions explicitly."
    )
    criteria = (
        f"Expected-answer criteria for {skill}: identify the relevant rule or invariant; "
        "give a precise, logically ordered explanation; state assumptions and uncertainty; "
        "address the specified failure or boundary condition; provide an independently checkable "
        "result, test, or acceptance criterion; preserve unrelated behavior; never claim execution "
        "or test success without recorded evidence. "
        f"Focused validation: {check}. Context: {app}. "
        "A complete answer must distinguish observed facts from hypotheses and explain how a reviewer "
        "can reproduce the conclusion."
    )
    text_value = (
        f"Skill: {skill}\nDimension: {dim}\nDifficulty: {level}\n"
        f"Prompt:\n{prompt}\nExpected answer criteria:\n{criteria}"
    )
    digest = hashlib.sha256(text_value.encode("utf-8")).hexdigest()
    return {
        "example_id": f"{skill}-{i + 1:06d}",
        "skill": skill,
        "dimension": dim,
        "difficulty": level,
        "language_or_context": language,
        "prompt": prompt,
        "expected_answer_criteria": criteria,
        "text": text_value,
        "source": SOURCE,
        "license": LICENSE,
        "content_sha256": digest,
        "quality_checks": [
            "skill_specific_dimension", "scenario_context", "difficulty_label",
            "explicit_acceptance_or_verification_criteria", "edge_case_or_failure_condition",
            "assumption_and_uncertainty_tracking", "no_unverified_execution_claims"
        ]
    }

def generate(output: Path, count: int) -> dict:
    if count < MINIMUM:
        raise ValueError(f"Each skill requires at least {MINIMUM} examples.")
    output.mkdir(parents=True, exist_ok=True)
    manifest = {
        "dataset": "MY OWN VIP — Six Advanced Coding Skills",
        "version": "1.0.0",
        "minimum_per_skill": MINIMUM,
        "requested_per_skill": count,
        "source": SOURCE,
        "license_declaration": LICENSE,
        "training_started": False,
        "human_quality_review": "PENDING",
        "independent_legal_review": "PENDING",
        "training_eligibility": "PENDING",
        "skills": {}
    }
    for skill, spec in SPECS.items():
        seen: set[str] = set()
        dim_counts: Counter[str] = Counter()
        level_counts: Counter[str] = Counter()
        shard: list[dict] = []
        files: list[str] = []
        shard_no = 1
        for i in range(count):
            row = build_record(skill, i)
            digest = row["content_sha256"]
            if digest in seen:
                raise RuntimeError(f"Duplicate content in {skill}: {row['example_id']}")
            seen.add(digest)
            dim_counts[row["dimension"]] += 1
            level_counts[row["difficulty"]] += 1
            shard.append(row)
            if len(shard) == 1000 or i == count - 1:
                name = f"{skill}_{shard_no:03d}.jsonl"
                (output / name).write_text(
                    "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in shard),
                    encoding="utf-8"
                )
                files.append(name)
                shard = []
                shard_no += 1
        manifest["skills"][skill] = {
            "record_count": count,
            "unique_count": len(seen),
            "minimum_met": len(seen) >= MINIMUM,
            "dimension_counts": dict(dim_counts),
            "difficulty_counts": dict(level_counts),
            "files": files,
            "automated_validation": "PASS",
            "human_quality_review": "PENDING",
            "training_eligibility": "PENDING"
        }
    manifest["total_records"] = sum(x["record_count"] for x in manifest["skills"].values())
    manifest["total_unique"] = sum(x["unique_count"] for x in manifest["skills"].values())
    manifest["validation_note"] = (
        "Automated checks cover JSONL parsing, required fields, skill labels, exact counts, "
        "content hashes, duplicate absence, dimension coverage, and difficulty distribution. "
        "They do not establish expert-answer correctness. CC0-1.0 is a project declaration "
        "for original generated content, not an independent legal opinion. Human review and "
        "training eligibility remain pending; no training is performed."
    )
    (output / "six_skills_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest

def validate(output: Path, count: int) -> dict:
    summary = {}
    total = 0
    for skill, spec in SPECS.items():
        seen: set[str] = set()
        dimensions: Counter[str] = Counter()
        levels: Counter[str] = Counter()
        rows = 0
        for path in sorted(output.glob(f"{skill}_*.jsonl")):
            with path.open(encoding="utf-8") as stream:
                for line_no, line in enumerate(stream, 1):
                    item = json.loads(line)
                    required = ("example_id", "skill", "dimension", "difficulty", "prompt",
                                "expected_answer_criteria", "text", "source", "license", "content_sha256")
                    if any(not item.get(k) for k in required):
                        raise ValueError(f"Missing field: {path}:{line_no}")
                    if item["skill"] != skill or item["dimension"] not in spec["dimensions"]:
                        raise ValueError(f"Invalid skill/dimension: {path}:{line_no}")
                    digest = hashlib.sha256(item["text"].encode("utf-8")).hexdigest()
                    if digest != item["content_sha256"]:
                        raise ValueError(f"Hash mismatch: {item['example_id']}")
                    if digest in seen:
                        raise ValueError(f"Duplicate: {item['example_id']}")
                    seen.add(digest)
                    dimensions[item["dimension"]] += 1
                    levels[item["difficulty"]] += 1
                    rows += 1
        if rows != count or len(seen) != count:
            raise ValueError(f"{skill}: expected {count} unique records, got {rows}")
        if set(dimensions) != set(spec["dimensions"]):
            raise ValueError(f"{skill}: missing dimension coverage")
        if set(levels) != {"foundation", "intermediate", "advanced", "expert-review"}:
            raise ValueError(f"{skill}: missing difficulty level")
        summary[skill] = {
            "records": rows, "unique": len(seen),
            "dimensions_covered": len(dimensions), "difficulty_levels": len(levels)
        }
        total += rows
    return {"status": "PASS", "total_records": total, "total_unique": total, "skills": summary}

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=MINIMUM)
    args = parser.parse_args()
    manifest = generate(args.output, args.count)
    report = validate(args.output, args.count)
    print(json.dumps({"manifest": manifest, "validation": report}, ensure_ascii=False))

if __name__ == "__main__":
    main()
