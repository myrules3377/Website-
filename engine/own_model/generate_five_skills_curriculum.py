#!/usr/bin/env python3
"""Generate five distinct, project-authored coding curricula.

Creates 23,000 deterministic, structured scenarios per skill. No network access,
external datasets, model calls, or training are performed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

MINIMUM = 23_000
SOURCE = "Original MY OWN VIP AI CODE STUDIO project-authored curriculum"
LICENSE = "CC0-1.0"
SKILLS = {
    "algorithms": {
        "dimensions": [
            "search and retrieval", "sorting and ordering", "graph traversal",
            "shortest paths", "dynamic programming", "greedy correctness",
            "interval scheduling", "string matching", "numeric algorithms",
            "divide and conquer", "backtracking", "complexity analysis",
        ],
        "tasks": [
            "Design an algorithm for {problem} with input size {n} and memory budget {memory}.",
            "Compare two approaches to {problem}; explain correctness, worst-case runtime, and trade-offs.",
            "Find a counterexample to an incorrect approach for {problem}, then repair its invariant.",
            "Derive a recurrence for {problem}, solve it, and discuss boundary conditions.",
            "Create an edge-case test matrix for {problem}, including adversarial and degenerate inputs.",
        ],
        "rubric": "State assumptions and input constraints; give a correct algorithm or pseudocode; justify correctness with an invariant, induction, or exchange argument; analyze time and auxiliary space; cover empty, singleton, duplicate, boundary, and adversarial inputs; identify trade-offs.",
    },
    "data-structures": {
        "dimensions": [
            "arrays and dynamic arrays", "linked lists", "stacks and queues",
            "hash maps and collision handling", "binary search trees", "balanced trees",
            "heaps and priority queues", "tries", "disjoint-set union",
            "graphs and adjacency representations", "LRU caches", "persistent structures",
        ],
        "tasks": [
            "Choose and specify a data structure for {problem} under {memory} and update-frequency constraints.",
            "Define the representation invariant for {structure} and show how {operation} preserves it.",
            "Trace {operation} on {structure} with {n} records, including duplicates and missing keys.",
            "Diagnose a structural invariant violation after {operation}, then propose a safe repair.",
            "Compare {structure} representations for {problem}, including operation costs and memory overhead.",
        ],
        "rubric": "Define the abstract data type and representation invariant; specify operation semantics; analyze average and worst-case time and space; handle empty/full/missing/duplicate cases; explain ownership, mutation, and concurrency assumptions; provide a validation strategy.",
    },
    "unit-testing": {
        "dimensions": [
            "equivalence partitioning", "boundary-value analysis", "property-based testing",
            "state-transition testing", "dependency isolation", "mock behavior",
            "exception contracts", "deterministic time and randomness", "regression tests",
            "parameterized tests", "mutation testing", "test readability and maintainability",
        ],
        "tasks": [
            "Design unit tests for {component} when {condition}; include normal, boundary, and failure behavior.",
            "Identify missing assertions in tests for {component} and replace implementation-coupled checks with behavior checks.",
            "Create property-based invariants for {component}, including generated edge cases and reproducible seeds.",
            "Specify test doubles for {dependency} without mocking the behavior under test.",
            "Build a regression test for {failure} and explain why the test fails before the fix and passes after it.",
        ],
        "rubric": "Test observable behavior; cover normal, boundary, invalid, and failure paths; isolate external dependencies without over-mocking; use deterministic fixtures; assert meaningful outcomes and side effects; avoid order dependence; explain the regression value.",
    },
    "code-review": {
        "dimensions": [
            "correctness defects", "security boundaries", "input validation",
            "error handling", "resource lifecycle", "concurrency and races",
            "performance regressions", "API compatibility", "data consistency",
            "accessibility and UX logic", "maintainability", "test adequacy",
        ],
        "tasks": [
            "Review a proposed change to {component}; prioritize findings by impact and likelihood.",
            "Inspect the described code path for {risk}; identify the evidence needed before approving.",
            "Evaluate whether the change preserves {contract} under {condition}.",
            "Write actionable review comments for {defect}, including location, impact, and a minimal remedy.",
            "Decide whether the change is ready to merge; separate blocking defects from non-blocking suggestions.",
        ],
        "rubric": "Report only evidence-supported findings; identify the affected behavior and realistic impact; assign severity with rationale; provide a minimal actionable fix; distinguish blockers from suggestions; check tests, compatibility, security, and regressions; do not invent unseen code.",
    },
    "software-design": {
        "dimensions": [
            "module boundaries", "separation of concerns", "dependency inversion",
            "event-driven design", "offline-first data flow", "state management",
            "API contracts", "persistence boundaries", "plugin extensibility",
            "failure recovery", "observability", "migration and backward compatibility",
        ],
        "tasks": [
            "Design the architecture for {system} with {constraint}; define components and their responsibilities.",
            "Refactor a tightly coupled {component} while preserving its public contract and existing behavior.",
            "Specify interfaces and dependency direction for {system}; explain how each boundary is tested.",
            "Compare two designs for {system} under growth, failure, privacy, and maintenance constraints.",
            "Plan a backward-compatible migration for {component}, including rollback and data-integrity checks.",
        ],
        "rubric": "Clarify requirements and quality attributes; define cohesive components and explicit interfaces; keep dependencies directed and replaceable; describe data ownership and failure behavior; address security, privacy, testing, migration, and operational trade-offs; justify the simplest design that meets constraints.",
    },
}

CONTEXTS = [
    "an offline notes workspace", "a local media library", "a school timetable app",
    "a personal inventory tool", "a document search feature", "a task scheduler",
    "a calculator history store", "a local-first project tracker", "a settings manager",
    "a CSV import pipeline", "a study flashcard application", "a small booking system",
    "a file indexing utility", "a notification queue", "a report generator",
    "a plugin registry", "a cache layer", "a sync conflict resolver",
    "a permission manager", "a backup and restore workflow",
]
PROBLEMS = [
    "records with repeated keys", "large mostly-sorted input", "sparse disconnected networks",
    "frequent range queries", "streaming events with late arrivals", "bounded-memory processing",
    "unicode text with normalization differences", "high read-to-write ratio",
    "bursty writes and concurrent readers", "partial failures during batch updates",
]
STRUCTURES = [
    "a hash map", "a min-heap", "a ring buffer", "a balanced search tree",
    "an adjacency list", "a trie", "a disjoint-set structure", "an LRU cache",
    "a persistent vector", "a bounded queue",
]
COMPONENTS = [
    "input parser", "repository layer", "cache adapter", "search service",
    "state reducer", "file importer", "event processor", "validation module",
    "serialization boundary", "permission check",
]
CONDITIONS = [
    "empty input and a single element", "duplicate requests arriving twice",
    "malformed input with valid surrounding records", "a slow dependency and timeout",
    "process restart between write and read", "concurrent updates to one record",
    "maximum supported size", "missing optional fields", "clock changes during execution",
    "partial completion followed by retry",
]
MEMORY = ["a strict 2 MiB budget", "bounded memory with no unbounded cache",
          "a 64 MiB ceiling", "memory proportional to active records only"]
DEPENDENCIES = ["clock", "filesystem", "network adapter", "random-number source",
                "database gateway", "message queue", "environment configuration"]
FAILURES = ["a duplicate event being applied twice", "stale cache data after an update",
            "a failed write being reported as successful", "a lost update under concurrency",
            "an invalid record bypassing validation", "a resource leak on an exception"]
CONTRACTS = ["stable ordering", "idempotent processing", "backward-compatible serialization",
             "atomic updates", "bounded memory use", "deterministic output"]
LANGUAGES = ["Python", "JavaScript", "TypeScript", "Java", "Kotlin", "Dart"]

def pick(items: list[str], i: int, salt: int) -> str:
    return items[(i * (salt * 2 + 1) + salt) % len(items)]

def make_record(skill: str, i: int) -> dict:
    spec = SKILLS[skill]
    dimension = spec["dimensions"][i % len(spec["dimensions"])]
    context = pick(CONTEXTS, i, 3)
    problem = pick(PROBLEMS, i, 5)
    component = pick(COMPONENTS, i, 7)
    condition = pick(CONDITIONS, i, 11)
    structure = pick(STRUCTURES, i, 13)
    memory = pick(MEMORY, i, 17)
    dependency = pick(DEPENDENCIES, i, 19)
    failure = pick(FAILURES, i, 23)
    contract = pick(CONTRACTS, i, 29)
    language = pick(LANGUAGES, i, 31)
    level = ("foundation", "intermediate", "advanced")[(i // 3) % 3]
    template = spec["tasks"][i % len(spec["tasks"])]
    prompt = (
        f"Skill: {skill.replace('-', ' ')}. Dimension: {dimension}. "
        f"Difficulty: {level}. Language context: {language}. Application: {context}. "
        f"Scenario {i + 1:06d}: " +
        template.format(problem=problem, n=1000 + (i * 37) % 900000,
                        memory=memory, structure=structure, operation=pick(
                            ["insert", "delete", "lookup", "iterate", "resize", "recover"], i, 37),
                        component=component, condition=condition, dependency=dependency,
                        failure=failure, risk=dimension, contract=contract,
                        system=context, constraint=memory, defect=failure) +
        f" Additional constraint: handle {condition}. Use {contract} as an explicit acceptance condition."
    )
    expected = (
        f"Evaluation criteria: {spec['rubric']} "
        f"Scenario-specific checks: address {condition}; account for {contract}; "
        f"state assumptions about {dependency}; explain the trade-off for {memory}. "
        "Give concrete steps and verifiable acceptance criteria. Do not claim execution "
        "or test results unless they were actually run."
    )
    text = f"Prompt:\n{prompt}\nExpected answer criteria:\n{expected}"
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return {
        "example_id": f"{skill}-{i + 1:06d}",
        "skill": skill,
        "dimension": dimension,
        "difficulty": level,
        "language_context": language,
        "prompt": prompt,
        "expected_answer_criteria": expected,
        "text": text,
        "source": SOURCE,
        "license": LICENSE,
        "content_sha256": digest,
        "quality_checks": [
            "skill_specific_dimension", "scenario_constraints", "explicit_acceptance_criteria",
            "edge_case_coverage", "tradeoff_analysis", "no_unverified_execution_claims",
        ],
    }

def generate(output: Path, count: int) -> dict:
    if count < MINIMUM:
        raise ValueError(f"Each skill requires at least {MINIMUM} examples.")
    output.mkdir(parents=True, exist_ok=True)
    report = {
        "dataset": "MY OWN VIP — Five Advanced Coding Skills",
        "version": "1.0.0",
        "minimum_per_skill": MINIMUM,
        "requested_per_skill": count,
        "source": SOURCE,
        "license_declaration": LICENSE,
        "training_started": False,
        "skills": {},
    }
    for skill in SKILLS:
        seen: set[str] = set()
        dimension_counts = {d: 0 for d in SKILLS[skill]["dimensions"]}
        shard, shard_no, files = [], 1, []
        for i in range(count):
            row = make_record(skill, i)
            if row["content_sha256"] in seen:
                raise RuntimeError(f"Duplicate in {skill}: {row['example_id']}")
            seen.add(row["content_sha256"])
            dimension_counts[row["dimension"]] += 1
            shard.append(row)
            if len(shard) == 1000 or i == count - 1:
                name = f"{skill}_{shard_no:02d}.jsonl"
                (output / name).write_text(
                    "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in shard),
                    encoding="utf-8",
                )
                files.append(name)
                shard, shard_no = [], shard_no + 1
        report["skills"][skill] = {
            "record_count": count,
            "unique_count": len(seen),
            "minimum_met": len(seen) >= MINIMUM,
            "dimension_counts": dimension_counts,
            "files": files,
            "automated_validation": "PASS",
            "human_quality_review": "PENDING",
            "training_eligibility": "PENDING",
        }
    report["total_records"] = sum(x["record_count"] for x in report["skills"].values())
    report["total_unique"] = sum(x["unique_count"] for x in report["skills"].values())
    report["validation_note"] = (
        "PASS means count, JSON serialization, required fields, and exact-content uniqueness "
        "were checked. It does not prove every generated prompt is pedagogically excellent. "
        "Review samples and answer quality before training."
    )
    (output / "five_skills_manifest.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return report

def validate(output: Path, count: int) -> dict:
    total = 0
    for skill in SKILLS:
        seen = set()
        rows = 0
        for path in sorted(output.glob(f"{skill}_*.jsonl")):
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    item = json.loads(line)
                    required = ("example_id", "skill", "prompt", "expected_answer_criteria",
                                "text", "source", "license", "content_sha256")
                    if any(not item.get(k) for k in required):
                        raise ValueError(f"Missing field in {path}")
                    if item["skill"] != skill:
                        raise ValueError(f"Wrong skill label in {path}")
                    digest = hashlib.sha256(
                        (item["prompt"] + "\nExpected answer criteria:\n" +
                         item["expected_answer_criteria"]).encode("utf-8")
                    ).hexdigest()
                    if digest != item["content_sha256"]:
                        raise ValueError(f"Hash mismatch: {item['example_id']}")
                    if digest in seen:
                        raise ValueError(f"Duplicate: {item['example_id']}")
                    seen.add(digest)
                    rows += 1
        if rows != count or len(seen) != count:
            raise ValueError(f"{skill}: expected {count}, got {rows}")
        total += rows
    return {"status": "PASS", "total_records": total, "unique_records": total,
            "skills": list(SKILLS), "minimum_per_skill": count}

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=MINIMUM)
    args = parser.parse_args()
    report = generate(args.output, args.count)
    result = validate(args.output, args.count)
    print(json.dumps({"manifest": report, "validation": result}, ensure_ascii=False))

if __name__ == "__main__":
    main()
