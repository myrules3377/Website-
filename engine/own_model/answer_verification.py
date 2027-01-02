"""Fail-closed answer authoring and verification for MY OWN VIP curricula.

This module never treats a rubric, self-reported test result, or answer presence
as proof of correctness. Only a bounded arithmetic reference expression can be
verified automatically here. Code execution and open-ended review remain pending
until handled by their dedicated isolated-test or human-review workflows.
"""
from __future__ import annotations

import argparse
import ast
import json
import operator
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}
_MAX_INTEGER_BITS = 256
_MAX_AST_NODES = 32


class UnsafeExpression(ValueError):
    """Raised when a reference expression is outside the safe arithmetic subset."""


def evaluate_reference_expression(expression: str) -> int:
    """Evaluate a bounded integer-only arithmetic expression without eval()."""
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 256:
        raise UnsafeExpression("Expression must be a non-empty string of at most 256 characters.")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise UnsafeExpression("Invalid arithmetic expression.") from exc
    nodes = list(ast.walk(tree))
    if len(nodes) > _MAX_AST_NODES:
        raise UnsafeExpression("Expression is too complex.")

    def visit(node: ast.AST) -> int:
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) is int:
            value = node.value
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            operand = visit(node.operand)
            value = operand if isinstance(node.op, ast.UAdd) else -operand
        elif isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPERATORS:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, (ast.FloorDiv, ast.Mod)) and right == 0:
                raise UnsafeExpression("Division by zero is not allowed.")
            value = _ALLOWED_OPERATORS[type(node.op)](left, right)
        else:
            raise UnsafeExpression(f"Unsupported expression element: {type(node).__name__}.")
        if value.bit_length() > _MAX_INTEGER_BITS:
            raise UnsafeExpression("Arithmetic result exceeds the configured size limit.")
        return value

    return visit(tree)


def verify_record(record: dict[str, Any]) -> dict[str, Any]:
    """Classify one answer packet without promoting unverified claims."""
    skill = record.get("skill_id") or record.get("category") or "uncategorized"
    prompt = record.get("prompt")
    answer = record.get("answer", record.get("expected_answer"))
    explanation = record.get("explanation")
    rubric = record.get("rubric") or record.get("expected_answer_criteria") or record.get("quality_criteria")
    method = record.get("verification_method", "unspecified")

    base = {"skill_id": skill, "verification_method": method}
    if not isinstance(prompt, str) or not prompt.strip():
        return {**base, "status": "MISSING_PROMPT", "reason": "A non-empty prompt is required."}
    if not isinstance(answer, str) or not answer.strip():
        return {**base, "status": "MISSING_ANSWER", "reason": "A complete answer target is required."}
    if not isinstance(explanation, str) or not explanation.strip():
        return {**base, "status": "MISSING_EXPLANATION", "reason": "A step-by-step explanation is required."}

    if method == "reference_expression":
        expression = record.get("answer_expression")
        if not isinstance(expression, str) or not expression.strip():
            return {**base, "status": "PENDING", "reason": "Reference expression is missing."}
        try:
            actual = evaluate_reference_expression(expression)
        except (UnsafeExpression, ArithmeticError) as exc:
            return {**base, "status": "FAILED", "reason": str(exc)}
        if str(actual) != answer.strip():
            return {**base, "status": "FAILED", "reason": "Reference expression does not match the answer target.", "computed_answer": str(actual)}
        return {**base, "status": "VERIFIED", "computed_answer": str(actual), "evidence": "Independent bounded arithmetic recomputation."}

    if method == "rubric_review" or rubric:
        return {**base, "status": "REVIEW_REQUIRED", "reason": "Open-ended answer requires documented reviewer assessment.", "rubric_present": bool(rubric)}
    if method in {"executable_test", "independent_human_review"}:
        return {**base, "status": "PENDING", "reason": "This validator does not execute untrusted code or attest a reviewer; attach independently verifiable evidence in the dedicated review workflow."}
    return {**base, "status": "PENDING", "reason": "No supported independent verification method is declared."}


def audit_records(records: list[dict[str, Any]], registry: dict[str, Any]) -> dict[str, Any]:
    expected_skills = {
        item["skill"] for item in registry.get("skill_catalog", [])
        if isinstance(item, dict) and isinstance(item.get("skill"), str)
    }
    by_skill: dict[str, Counter[str]] = defaultdict(Counter)
    results = []
    for record in records:
        if not isinstance(record, dict):
            result = {"skill_id": "uncategorized", "status": "INVALID_RECORD", "reason": "Each JSONL row must be an object."}
        else:
            result = verify_record(record)
        results.append(result)
        by_skill[result["skill_id"]][result["status"]] += 1

    present_skills = set(by_skill)
    return {
        "schema_version": "1.0.0",
        "records_seen": len(records),
        "status_counts": dict(sorted(Counter(row["status"] for row in results).items())),
        "skill_counts": {skill: dict(sorted(counts.items())) for skill, counts in sorted(by_skill.items())},
        "registered_skills": len(expected_skills),
        "skills_with_records": len(present_skills & expected_skills),
        "skills_without_records": sorted(expected_skills - present_skills),
        "verified_records": sum(row["status"] == "VERIFIED" for row in results),
        "training_eligible": False,
        "policy": "This report is an answer-quality audit only. Training remains blocked until every registered skill has sufficient verified records and all independent review, provenance, privacy, split, and workflow gates pass.",
        "results": results,
    }


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_number}.") from exc
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit curriculum answer targets; never starts training.")
    parser.add_argument("--input", required=True, type=Path, help="JSONL answer packets.")
    parser.add_argument("--registry", required=True, type=Path, help="ALL_SKILLS_MASTER_REGISTRY.json.")
    parser.add_argument("--output", required=True, type=Path, help="JSON audit report.")
    args = parser.parse_args()
    registry = json.loads(args.registry.read_text(encoding="utf-8"))
    report = audit_records(read_jsonl(args.input), registry)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "results"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
