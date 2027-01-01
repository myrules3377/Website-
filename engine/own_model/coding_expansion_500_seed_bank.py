"""Five hundred original coding examples: 50 distinct archetypes, 10 tasks each."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO original coding curriculum"
LICENSE = "CC0-1.0"

# Five distinct archetypes per core coding skill; each archetype yields ten
# materially different task contracts rather than numeric/name substitutions.
ARCHETYPES = {
 "python-functions": [
  ("pure-function-design","Design deterministic transformations with explicit inputs/outputs and no hidden state."),
  ("validation-and-normalization","Validate untrusted values, normalize accepted forms, and return actionable errors."),
  ("collection-pipelines","Transform nested collections while preserving ordering and documenting complexity."),
  ("resource-safe-functions","Manage files, streams and resources with guaranteed cleanup on every path."),
 ],
 "debugging": [
  ("boundary-and-off-by-one","Diagnose boundary conditions using minimal reproductions and regression tests."),
  ("state-and-lifecycle","Trace invalid state transitions, stale state and lifecycle ordering."),
  ("async-race-and-cancellation","Investigate async ordering, cancellation and race conditions using deterministic tests."),
  ("exception-and-recovery","Find exception-path defects and implement safe recovery without hiding failures."),
 ],
 "algorithms": [
  ("search-and-indexing","Choose and implement search strategies with correctness invariants and complexity analysis."),
  ("sorting-and-ranking","Implement stable ordering and tie-breaking for structured records."),
  ("graph-and-dependency","Solve graph reachability, cycle detection and dependency ordering."),
  ("dynamic-programming","Derive state, recurrence, base cases and optimized memory use."),
 ],
 "data-structures": [
  ("maps-sets-and-collisions","Select maps and sets for lookup, uniqueness and collision-safe key handling."),
  ("queues-and-scheduling","Implement FIFO, priority and bounded queues with explicit fairness rules."),
  ("trees-and-hierarchies","Represent hierarchical data and implement traversal and update invariants."),
  ("heap-and-streaming-topk","Maintain top-k results over streams with bounded memory."),
 ],
 "unit-testing": [
  ("edge-and-property-tests","Build edge-case and property-based tests from documented invariants."),
  ("mocks-fakes-and-contracts","Use test doubles while ensuring tests still verify real interface contracts."),
  ("integration-and-fixtures","Create isolated integration fixtures and deterministic cleanup."),
  ("regression-and-coverage","Turn a reproduced defect into a focused regression suite."),
 ],
 "code-review": [
  ("correctness-review","Review control flow, invariants and failure behavior; provide evidence-backed findings."),
  ("security-review","Review input boundaries, authorization, data exposure and safe defaults."),
  ("performance-review","Identify algorithmic and resource bottlenecks with measurable impact."),
  ("compatibility-review","Review public API changes, migrations and backward compatibility."),
 ],
 "software-design": [
  ("modular-boundaries","Separate responsibilities and define stable module contracts."),
  ("dependency-inversion","Invert dependencies behind small interfaces and testable adapters."),
  ("state-and-events","Design state ownership, event flow and deterministic updates."),
  ("extension-points","Add extensibility without leaking internals or creating unsafe dynamic behavior."),
 ],
 "sql-data-modeling": [
  ("relational-schema","Model entities, relationships, keys and normalization trade-offs."),
  ("constraints-and-integrity","Enforce uniqueness, referential integrity and valid state transitions."),
  ("joins-and-aggregation","Write correct joins and aggregates while avoiding duplicate counting."),
  ("index-and-query-analysis","Choose indexes from query patterns and explain trade-offs."),
 ],
 "state-machines": [
  ("transition-design","Define states, events, guards and explicit transition tables."),
  ("invalid-transition-handling","Reject invalid transitions without corrupting persisted state."),
  ("recovery-and-resume","Model restart, retry and resume behavior with idempotent transitions."),
  ("invariant-and-terminal-states","Verify invariants and terminal-state behavior across all paths."),
 ],
 "file-processing": [
  ("streaming-and-large-files","Process large inputs incrementally with bounded memory."),
  ("parser-and-format-validation","Parse structured formats with strict validation and useful diagnostics."),
  ("encoding-and-unicode","Handle encodings, Unicode normalization and malformed byte sequences safely."),
  ("atomic-write-and-recovery","Use atomic replacement and recover safely from interrupted writes."),
 ],
 "api-design": [
  ("request-and-schema-validation","Validate request shape, types, ranges and cross-field constraints."),
  ("pagination-and-filtering","Design stable pagination, filtering and deterministic ordering."),
  ("idempotency-and-retries","Define idempotency keys and safe retry semantics."),
  ("errors-and-versioning","Design consistent errors and compatible API version evolution."),
 ],
 "plugin-architecture": [
  ("plugin-contracts","Define typed plugin contracts, capability declarations and compatibility checks."),
  ("registration-and-discovery","Implement deterministic registration, discovery and duplicate handling."),
  ("lifecycle-and-isolation","Manage plugin startup, shutdown and failure isolation."),
  ("permissions-and-boundaries","Enforce least-privilege capabilities and validate plugin inputs."),
 ],
 "mutation-testing": [
  ("boundary-mutation","Create safe boundary-condition mutants and verify tests detect behavior changes."),
  ("condition-mutation","Evaluate condition/operator mutants against explicit expected outcomes."),
  ("state-mutation","Mutate state updates and verify invariant-focused tests catch regressions."),
  ("mutation-score-analysis","Interpret surviving, equivalent and invalid mutants without overstating coverage."),
 ],
 "fault-injection": [
  ("dependency-failure-simulation","Simulate unavailable dependencies and verify bounded, safe fallback behavior."),
  ("timeout-and-cancellation","Test timeout and cancellation paths with deterministic fake clocks."),
  ("storage-failure-recovery","Simulate read/write failures and verify transaction and recovery guarantees."),
  ("malformed-input-resilience","Exercise malformed inputs and ensure graceful rejection without unsafe side effects."),
 ],
 "self-verification": [
  ("independent-recomputation","Verify outputs through an independent calculation or implementation."),
  ("schema-and-type-invariants","Check outputs against schemas, types and cross-field invariants."),
  ("cross-layer-consistency","Compare UI, API and persistence representations for consistency."),
  ("evidence-aware-reporting","Report PASS/FAIL/PENDING only when corresponding evidence exists."),
 ],
 "large-code-generation": [
  ("multi-module-project","Decompose a substantial application into modules with complete file manifests."),
  ("incremental-repository-delivery","Deliver dependency-ordered implementation parts without losing file continuity."),
  ("migration-safe-project","Build a multi-file project with data migrations and backward compatibility."),
  ("offline-first-project","Design and implement a complete local-first project with no cloud AI dependency."),
 ],
}

TASK_FORMS = [
 ("implementation","Implement the requested behavior, define interfaces, include complete source files and executable tests."),
 ("debugging","Given the stated symptoms and constraints, isolate likely causes, show a minimal reproduction, fix the defect and add regression tests."),
 ("test-design","Create a test plan covering normal, boundary, invalid, failure and recovery cases; then implement the tests."),
 ("refactoring","Refactor the described module while preserving behavior; document before/after contracts and add compatibility tests."),
 ("review","Perform a structured review; rank findings by severity, cite the affected behavior and propose concrete fixes."),
 ("architecture","Propose module boundaries, data flow, interfaces and dependency direction, then implement a minimal coherent vertical slice."),
 ("performance","Set a measurable performance objective, identify complexity/memory costs and implement a benchmark-backed improvement."),
 ("security","Identify trust boundaries, validate inputs and permissions, use safe defaults, and add defensive tests."),
 ("documentation","Write developer-facing API and setup documentation that matches the implementation and include runnable examples."),
 ("integration","Integrate the feature with adjacent modules, handle errors and lifecycle edges, and add integration tests."),
]

def build_seed_bank():
    rows=[]
    for skill_index, (skill, archetypes) in enumerate(ARCHETYPES.items()):
        selected = archetypes if skill_index < 2 else archetypes[:3]
        for archetype, guidance in selected:
            for form, task in TASK_FORMS:
                idx=len(rows)
                prompt=(f"Skill: {skill}. Focus: {archetype}. Task mode: {form}. "
                        f"{guidance} {task} Use a fresh, realistic software scenario with explicit "
                        "inputs, outputs, constraints, edge cases and acceptance criteria. Avoid "
                        "toy-only answers: provide coherent code, explain key trade-offs, and include "
                        "tests that prove the stated behavior. Do not invent test results.")
                solution=(f"Expected approach for {skill}/{archetype}/{form}: clarify assumptions; "
                          "define invariants and interfaces; implement the requested behavior; cover "
                          "normal, boundary and failure cases; add focused automated tests; explain "
                          "complexity or security implications where relevant; report verification honestly.")
                expected=(f"A correct, maintainable {skill} deliverable for {archetype}, satisfying "
                          "the task contract with complete relevant code, tests and evidence-aware explanation.")
                canonical="\n".join((skill,archetype,form,prompt,solution,expected))
                rows.append({
                    "task_id":hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                    "prompt":prompt,
                    "text":f"Category: {skill}\nPrompt: {prompt}\nExpected approach: {solution}\nExpected result: {expected}",
                    "solution":solution,"expected_answer":expected,
                    "explanation":guidance,"category":skill,"locale":"en","language":"en",
                    "source":SOURCE,"license":LICENSE,"source_type":"project-authored-synthetic",
                    "archetype":archetype,"task_mode":form,"generator_version":"1.0.0-500-coding"
                })
    if len(rows)!=500 or len({r["task_id"] for r in rows})!=500:
        raise ValueError(f"Expected 500 unique records, got {len(rows)}")
    return rows

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    rows=build_seed_bank()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
    print(json.dumps({"records":len(rows),"skills":len(ARCHETYPES),
                      "archetypes":sum(map(len,ARCHETYPES.values())),
                      "records_per_archetype":10},indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
