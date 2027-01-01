"""Generate 4,800 original examples: exactly 200 for each of the 24 policy skills."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

SOURCE = "MY OWN VIP AI CODE STUDIO original per-skill expansion curriculum"
LICENSE = "CC0-1.0"

# Ten skill-specific learning dimensions for each policy skill.
DIMENSIONS = {
"python-functions": ["pure transformations and contracts","input validation and normalization","iterators and generators","resource lifetime and cleanup","exceptions and typed errors","numeric precision and units","immutability and side-effect control","generic functions and typing","performance and complexity","property-based edge-case design"],
"debugging": ["minimal reproduction and isolation","boundary and off-by-one defects","state lifecycle and stale values","async ordering and cancellation","exception-path diagnosis","data corruption and recovery","performance regression diagnosis","compatibility regression diagnosis","configuration and environment diagnosis","regression test construction"],
"algorithms": ["search and indexing","stable sorting and ranking","graph traversal and reachability","dependency ordering and cycle detection","dynamic programming","greedy strategy correctness","interval and sweep-line reasoning","string and text algorithms","streaming and bounded-memory algorithms","complexity and trade-off analysis"],
"data-structures": ["maps and collision handling","sets and uniqueness invariants","queues and fairness","priority queues and scheduling","trees and hierarchical updates","heaps and top-k streams","tries and prefix lookup","linked structures and ownership","cache eviction policies","memory and operation complexity"],
"unit-testing": ["boundary and equivalence classes","property and invariant tests","mocks fakes and contract tests","integration fixtures and cleanup","regression tests","async and concurrency tests","failure and recovery tests","deterministic clocks and randomness","test isolation and repeatability","coverage gap analysis"],
"code-review": ["correctness and control flow","security boundaries and authorization","performance and complexity","resource lifecycle and leaks","API compatibility","data integrity and migrations","error handling and observability","accessibility and usability","test adequacy","maintainability and documentation"],
"software-design": ["module boundaries and cohesion","dependency inversion","domain modeling","state ownership and events","interface segregation","extension points and plugins","error boundaries","offline-first architecture","migration and compatibility","testability and maintainability"],
"sql-data-modeling": ["relational schema design","normalization and denormalization","keys and referential integrity","constraints and transactions","joins and duplicate prevention","aggregation correctness","indexes and query plans","pagination and stable ordering","migration and rollback","read-only reporting and data validation"],
"state-machines": ["state and event modeling","guard conditions and transitions","invalid transition rejection","terminal state invariants","retry and idempotency","restart and resume","concurrent event ordering","persistence and migration","audit history","model-based transition testing"],
"file-processing": ["streaming large files","format and schema parsing","encoding and Unicode","path and filename validation","atomic writes","temporary file cleanup","partial failure recovery","bounded-memory batch processing","metadata and content validation","safe import and export"],
"api-design": ["request schema validation","response contracts","pagination and filtering","idempotency and retry semantics","consistent error models","versioning and compatibility","authentication and authorization boundaries","rate and resource limits","observability and diagnostics","contract and integration testing"],
"plugin-architecture": ["typed plugin contracts","registration and discovery","version compatibility","startup and shutdown lifecycle","capability permissions","failure isolation","dependency resolution","configuration validation","extension testing","safe local plugin storage"],
"multi-step-arithmetic-en": ["multi-operation word problems","fractions and ratios","percentages and discounts","unit conversions","time and schedules","money and change","averages and weighted values","rate and distance","order of operations","independent answer verification"],
"multi-step-arithmetic-roman-urdu": ["rozmarra hisaab ke multi-step sawal","fractions aur ratios","percentages aur discounts","units ki tabdeeli","waqt aur schedules","paise aur baqi raqam","average aur weighted values","raftaar aur fasla","operations ki durust tarteeb","jawab ki alag se tasdeeq"],
"multi-step-arithmetic-urdu": ["روزمرہ حساب کے کئی مرحلوں والے سوال","کسر اور تناسب","فیصد اور رعایت","اکائیوں کی تبدیلی","وقت اور شیڈول","رقم اور بقایا","اوسط اور وزنی اوسط","رفتار اور فاصلہ","عملیات کی درست ترتیب","جواب کی الگ تصدیق"],
"transitive-deduction": ["relationship chains","containment and membership","before-after relations","dependency implications","identity and equivalence","negative constraints","multi-hop conclusions","insufficient evidence detection","contradiction detection","proof trace construction"],
"ordering-constraints": ["precedence constraints","partial order reasoning","topological ordering","resource scheduling","deadline constraints","parallel task grouping","cycle and conflict detection","stable tie-breaking","constraint satisfaction","solution verification"],
"python-code-tracing": ["variable and scope tracing","loop and branch tracing","function call stacks","mutable object behavior","iterator and generator state","exception flow","recursion tracing","comprehension evaluation","async control-flow concepts","output prediction with evidence"],
"conditional-logic": ["boolean expressions","nested conditions","boundary comparisons","truth tables","guard clauses","compound business rules","missing and null values","decision tables","contradictory conditions","condition simplification"],
"ethical-cybersecurity-defensive": ["secure configuration review","dependency vulnerability triage","input validation and output encoding","authentication design review","authorization and least privilege","secret handling and rotation policy","logging and privacy review","backup and recovery planning","incident response documentation","defensive threat modeling"],
"mutation-testing": ["boundary mutations","condition mutations","state update mutations","return value mutations","exception behavior mutations","collection operation mutations","mutation equivalence analysis","surviving mutant diagnosis","test suite strengthening","mutation score interpretation"],
"fault-injection": ["dependency outage simulation","timeout and cancellation","storage failure simulation","malformed input resilience","partial write recovery","resource exhaustion handling","clock and scheduling faults","retry and backoff validation","transaction rollback","graceful degradation tests"],
"self-verification": ["independent recomputation","schema and type invariants","cross-layer consistency","source-to-output traceability","edge-case rechecking","assumption validation","test evidence inspection","uncertainty and limitation reporting","regression comparison","honest status classification"],
"large-code-generation": ["multi-module application delivery","repository architecture and file manifest","large project decomposition","dependency-ordered continuation","complete tests and documentation","offline-first project implementation","migration-safe project evolution","error recovery across modules","security and performance integration","release readiness and reproducible builds"]
}

SCENARIOS = [
("personal organizer","Build or analyze a local personal organizer with clear data ownership and predictable behavior."),
("school administration","Handle a school administration workflow with validated records and understandable reports."),
("library catalog","Support a library catalog with search, borrowing states and consistent record updates."),
("inventory tracker","Process inventory movements while preserving stock and transaction invariants."),
("media collection","Manage a local media collection with metadata, filtering and robust file handling."),
("offline notes","Support an offline notes workflow with reliable persistence and recovery."),
("appointment planner","Handle appointment scheduling, conflicts and time-zone assumptions explicitly."),
("expense ledger","Process an expense ledger with accurate totals and auditable changes."),
("project workspace","Support a multi-user-shaped project domain while keeping authorization rules explicit."),
("learning tracker","Track lessons and progress with clear completion rules and accessible feedback."),
("document archive","Organize document metadata and imports with safe validation and recovery."),
("device settings","Manage device preferences with defaults, migrations and invalid-value handling."),
("helpdesk queue","Handle support requests with priorities, lifecycle states and auditability."),
("delivery planner","Plan deliveries with ordering, constraints and transparent failure handling."),
("booking calendar","Manage bookings, overlaps, cancellations and consistent state transitions."),
("reporting dashboard","Produce trustworthy summaries without double counting or hiding missing data."),
("plugin workbench","Extend a local application through explicit plugin contracts and permissions."),
("file conversion tool","Process files incrementally with format checks and safe temporary storage."),
("code workspace","Support a developer workspace with maintainable modules and executable tests."),
("game level editor","Handle deterministic editor operations, undoable changes and data validation.")
]

MODES = [
("implementation","Implement the feature with complete relevant code, explicit interfaces and executable tests."),
("debugging","Diagnose a concrete failure from symptoms, isolate its cause, fix it and add a regression test."),
("test-design","Design and implement normal, boundary, invalid-input, failure and recovery tests."),
("refactoring","Refactor while preserving observable behavior; document contracts and add compatibility checks."),
("review","Review the design or code, rank evidence-backed findings and propose precise repairs."),
("architecture","Define responsibilities, data flow, invariants and dependencies, then implement a coherent vertical slice."),
("performance","Set a measurable objective, analyze complexity and memory use, and verify the optimization with a benchmark plan."),
("security","Identify trust boundaries, apply defensive validation and least privilege, and add safe negative tests."),
("documentation","Write accurate API, usage and troubleshooting documentation with runnable examples."),
("integration","Integrate adjacent components, handle lifecycle and failure paths, and add integration tests.")
]

def build_seed_bank():
    rows=[]
    for skill, dimensions in DIMENSIONS.items():
        for dim_index, dimension in enumerate(dimensions):
            for scenario_index, (scenario, context) in enumerate(SCENARIOS):
                mode, task = MODES[(dim_index * 7 + scenario_index * 3) % len(MODES)]
                prompt=(f"Skill: {skill}. Learning dimension: {dimension}. Scenario: {scenario}. "
                        f"{context} Task mode: {mode}. {task} Apply the skill-specific dimension "
                        "to this scenario. State assumptions, inputs, outputs, invariants, edge cases "
                        "and acceptance criteria. Give a concrete, internally consistent worked task "
                        "or implementation, not generic advice. Include a test or independently "
                        "checkable expected result. Do not invent execution evidence.")
                solution=(f"Expected approach for {skill}: identify the relevant {dimension} principles; "
                          f"model the {scenario} requirements; state assumptions and invariants; "
                          "work through the requested task step by step; cover normal, boundary and "
                          "failure cases; provide a concrete expected result and a verification method.")
                expected=(f"A correct, skill-specific {skill} result for the {scenario} scenario, "
                          "with explicit reasoning, applicable code or worked solution, edge-case handling "
                          "and a verifiable acceptance condition.")
                canonical="\n".join((skill,dimension,scenario,mode,prompt,solution,expected))
                rows.append({
                    "task_id":hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                    "prompt":prompt,"text":f"Category: {skill}\nPrompt: {prompt}\nExpected approach: {solution}\nExpected result: {expected}",
                    "solution":solution,"expected_answer":expected,"explanation":context,
                    "category":skill,"locale":("roman-ur" if skill == "multi-step-arithmetic-roman-urdu" else "ur" if skill == "multi-step-arithmetic-urdu" else "en"),
                    "language":("roman-ur" if skill == "multi-step-arithmetic-roman-urdu" else "ur" if skill == "multi-step-arithmetic-urdu" else "en"),
                    "source":SOURCE,"license":LICENSE,"source_type":"project-authored-synthetic",
                    "dimension":dimension,"scenario":scenario,"task_mode":mode,
                    "generator_version":"1.0.0-per-skill-200"
                })
    expected={skill:200 for skill in DIMENSIONS}
    from collections import Counter
    counts=Counter(row["category"] for row in rows)
    if len(rows)!=4800 or len({r["task_id"] for r in rows})!=4800 or dict(counts)!=expected:
        raise ValueError(f"Expected exactly 200 unique records per skill; got {dict(counts)}")
    return rows

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    rows=build_seed_bank()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows),encoding="utf-8")
    print(json.dumps({"records":len(rows),"skills":len(DIMENSIONS),"per_skill":200,
                      "dimensions_per_skill":10,"scenarios_per_dimension":20},ensure_ascii=False,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
