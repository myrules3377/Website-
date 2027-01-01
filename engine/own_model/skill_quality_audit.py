"""Measure per-skill semantic/template diversity; parse both structured and legacy category metadata."""
from __future__ import annotations

import argparse
import ast
import json
import re
from collections import defaultdict
from pathlib import Path


def _normalize_text(value: str) -> str:
    value = re.sub(r"\b[0-9a-f]{8,}\b", "<ID>", value, flags=re.I)
    value = re.sub(r"\b\d+(?:\.\d+)?\b", "<N>", value)
    value = re.sub(r"'[^']*'|\"[^\"]*\"", "<STR>", value)
    return " ".join(value.casefold().split())


class _EraseConstants(ast.NodeTransformer):
    def visit_Constant(self, node):
        return ast.copy_location(ast.Constant(value="<CONST>"), node)


def _solution_fingerprint(row: dict) -> str:
    solution = str(row.get("solution", "")).strip()
    language = str(row.get("solution_language", "")).lower()
    if language == "python":
        try:
            tree = ast.parse(solution)
            tree = _EraseConstants().visit(tree)
            return "python:" + ast.dump(tree, include_attributes=False)
        except SyntaxError:
            return "python-invalid:" + _normalize_text(solution)
    if language == "sql":
        return "sql:" + _normalize_text(solution)
    return language + ":" + _normalize_text(solution)


def _category(row: dict) -> str | None:
    category = row.get("category")
    if isinstance(category, str) and category.strip():
        return category.strip()
    text = row.get("text", "")
    match = re.search(r"(?m)^Category:\s*([^\r\n]+)", text) if isinstance(text, str) else None
    return match.group(1).strip() if match else None


def audit_quality(records: list[dict], profiles: dict) -> dict:
    required = set(profiles["skills"])
    grouped = defaultdict(list)
    unrecognized = 0
    for row in records:
        category = _category(row) if isinstance(row, dict) else None
        if category not in required:
            unrecognized += 1
            continue
        grouped[category].append(row)

    min_prompts = int(profiles["minimum_distinct_prompt_archetypes_per_skill"])
    min_solutions = int(profiles["minimum_distinct_solution_structures_per_skill"])
    results = {}
    for skill, dimensions in profiles["skills"].items():
        rows = grouped[skill]
        prompt_templates = {_normalize_text(str(row.get("prompt", ""))) for row in rows}
        solution_shapes = {_solution_fingerprint(row) for row in rows}
        prompt_count = len(prompt_templates)
        solution_count = len(solution_shapes)
        results[skill] = {
            "records": len(rows),
            "required_dimensions": dimensions,
            "distinct_prompt_archetypes_observed": prompt_count,
            "distinct_solution_structures_observed": solution_count,
            "prompt_diversity_gate": prompt_count >= min_prompts,
            "solution_diversity_gate": solution_count >= min_solutions,
            "status": "PASS" if prompt_count >= min_prompts and solution_count >= min_solutions else "NEEDS_DIVERSITY"
        }

    passed = sum(item["status"] == "PASS" for item in results.values())
    return {
        "profile_version": profiles["profile_version"],
        "skill_count": len(required),
        "skills_passing_diversity_gates": passed,
        "skills_needing_diversity_work": len(required) - passed,
        "unrecognized_records": unrecognized,
        "minimum_prompt_archetypes": min_prompts,
        "minimum_solution_structures": min_solutions,
        "skills": results,
        "training_enabled": False,
        "note": "This is a structural diversity screen, not proof of correctness, language quality, licensing, or model capability. Human and semantic review remain required."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit per-skill prompt and solution diversity.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--profiles", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    profiles = json.loads(args.profiles.read_text(encoding="utf-8"))
    records = [json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines() if line.strip()]
    report = audit_quality(records, profiles)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
