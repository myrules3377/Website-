"""Create five focused, project-authored logical examples for each of 24 skills (120 total)."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

SKILL_FOCUS = {
    "python-functions": "Function contracts, pure transformations, validation, and edge-case behavior",
    "debugging": "Root-cause isolation, state transitions, reproducibility, and regression prevention",
    "algorithms": "Correctness invariants, ordering, reachability, and complexity trade-offs",
    "data-structures": "Representation invariants, operation semantics, uniqueness, and complexity",
    "unit-testing": "Arrange-act-assert, boundary partitions, independent oracles, and failure behavior",
    "code-review": "Evidence-based correctness, security boundaries, compatibility, and maintainability",
    "software-design": "Cohesion, coupling, ownership, dependency direction, and offline-first boundaries",
    "sql-data-modeling": "Keys, constraints, transaction boundaries, joins, and aggregation correctness",
    "state-machines": "Legal transitions, guards, terminal states, retries, and idempotency",
    "file-processing": "Streaming, schema validation, atomicity, encoding, and partial-failure recovery",
    "api-design": "Request contracts, authorization, idempotency, pagination, and stable errors",
    "plugin-architecture": "Typed contracts, capability boundaries, lifecycle, versioning, and failure isolation",
    "multi-step-arithmetic-en": "Multi-step arithmetic, units, ratios, and independent calculation checks",
    "multi-step-arithmetic-roman-urdu": "Roman Urdu multi-step hisaab, units, ratios, aur jawab ki tasdeeq",
    "multi-step-arithmetic-urdu": "اردو میں کئی مرحلوں کا حساب، اکائیاں، تناسب اور جواب کی تصدیق",
    "transitive-deduction": "Multi-hop implications, relation chains, contradictions, and insufficient evidence",
    "ordering-constraints": "Precedence graphs, partial orders, cycle detection, and valid schedules",
    "python-code-tracing": "Variable state, branch execution, mutation, call order, and exact output tracing",
    "conditional-logic": "Boolean equivalence, boundary conditions, null handling, and decision tables",
    "ethical-cybersecurity-defensive": "Defensive threat modeling, least privilege, secure configuration, and safe remediation",
    "mutation-testing": "Mutant behavior, distinguishing tests, equivalent mutants, and score interpretation",
    "fault-injection": "Controlled failure scenarios, recovery invariants, retries, and graceful degradation",
    "self-verification": "Independent recomputation, evidence checks, assumptions, and honest uncertainty",
    "large-code-generation": "Project decomposition, dependency order, cross-file contracts, and end-to-end verification"
}

LOGIC_CASES = [
    ("boundary", "A value is exactly at the documented lower boundary. Determine whether it is accepted and explain the contract."),
    ("conflict", "Two requirements appear to conflict. Identify the governing invariant and state which outcome is valid."),
    ("failure", "A dependent operation fails after an earlier step succeeded. Determine the safe resulting state and recovery action."),
    ("duplicate", "The same logical input is submitted twice. Determine whether the result should duplicate, overwrite, or remain idempotent."),
    ("evidence", "The available observations do not prove one unique outcome. State what can be concluded and what remains unknown."),
]

def build_seed_bank():
    records = []
    for skill, focus in SKILL_FOCUS.items():
        for index, (kind, scenario) in enumerate(LOGIC_CASES, start=1):
            prompt = (
                f"Skill: {skill}. Logical case {index}: {kind}. Focus: {focus}. "
                f"{scenario} Work through this concrete decision for a local offline-first "
                "application. State the relevant inputs, assumptions, invariant, valid outcome, "
                "and one counterexample that would violate the invariant. Give a concise worked "
                "solution and a testable acceptance condition. Do not claim execution."
            )
            expected = (
                f"Expected reasoning for {skill}: apply {focus}; preserve the invariant; "
                f"for case '{kind}', distinguish the valid state from the counterexample; "
                "if evidence is insufficient, explicitly report the missing fact instead of guessing."
            )
            explanation = (
                f"This example tests {focus} using a {kind} decision. A correct response must "
                "connect its conclusion to the stated invariant and make the acceptance condition "
                "independently checkable."
            )
            canonical = f"{skill}|{kind}|{prompt}"
            records.append({
                "task_id": "vip-logical-" + hashlib.sha256(canonical.encode()).hexdigest()[:16],
                "category": skill,
                "dimension": focus,
                "scenario": kind,
                "locale": "roman-ur" if skill.endswith("roman-urdu") else ("ur" if skill.endswith("urdu") else "en"),
                "language": "roman-urdu" if skill.endswith("roman-urdu") else ("urdu-script" if skill.endswith("urdu") else "english-or-other"),
                "task_mode": "logical-reasoning",
                "prompt": prompt,
                "text": f"Category: {skill}\\n" + prompt + "\\n" + expected,
                "solution": expected,
                "expected_answer": expected,
                "explanation": explanation,
                "source": "MY OWN VIP AI CODE STUDIO project-authored logical seed bank",
                "source_type": "project-authored-synthetic",
                "license": "CC0-1.0",
            })
    return records

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = build_seed_bank()
    path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n", encoding="utf-8")
    print(json.dumps({"generated": len(rows), "per_skill": 5, "skills": len(SKILL_FOCUS)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
