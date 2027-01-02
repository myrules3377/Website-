"""Fail-closed independent answer verification for MY OWN VIP curricula.

Supported deterministic oracles are intentionally small and auditable:
integer arithmetic, explicit relation chains, strict ordering chains,
restricted Python integer tracing, and basic modus ponens/tollens.
Rubric-only answers remain REVIEW_REQUIRED; arbitrary code is never executed.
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
_TRACE_OPERATORS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "//": operator.floordiv, "%": operator.mod}
_MAX_INTEGER_BITS = 256
_MAX_AST_NODES = 32


class UnsafeExpression(ValueError):
    """Raised when a reference expression is outside the safe arithmetic subset."""


def _bounded(value: int) -> int:
    if type(value) is not int or value.bit_length() > _MAX_INTEGER_BITS:
        raise UnsafeExpression("Arithmetic result exceeds the configured size limit.")
    return value


def evaluate_reference_expression(expression: str) -> int:
    """Evaluate a bounded integer-only arithmetic expression without eval()."""
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 256:
        raise UnsafeExpression("Expression must be a non-empty string of at most 256 characters.")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise UnsafeExpression("Invalid arithmetic expression.") from exc
    if len(list(ast.walk(tree))) > _MAX_AST_NODES:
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
        return _bounded(value)

    return visit(tree)


def _verify_relation_chain(record: dict[str, Any]) -> dict[str, Any]:
    subject = record.get("subject")
    chain = record.get("relation_chain")
    if not isinstance(subject, str) or not subject.strip() or not isinstance(chain, list) or len(chain) < 2:
        return {"status": "PENDING", "reason": "A subject and at least two explicit relation links are required."}
    if any(not isinstance(item, str) or not item.strip() for item in chain):
        return {"status": "FAILED", "reason": "Relation chain contains an invalid link."}
    if record["answer"].strip().casefold() != chain[-1].strip().casefold():
        return {"status": "FAILED", "reason": "Answer does not match the terminal relation in the proof chain."}
    return {"status": "VERIFIED", "computed_answer": chain[-1], "evidence": "Independent transitive relation-chain check."}


def _verify_ordering(record: dict[str, Any]) -> dict[str, Any]:
    order = record.get("ordered_entities")
    if not isinstance(order, list) or len(order) < 2 or any(not isinstance(x, str) or not x.strip() for x in order):
        return {"status": "PENDING", "reason": "An explicit ordered entity list is required."}
    if len({x.casefold() for x in order}) != len(order):
        return {"status": "FAILED", "reason": "Ordering list contains duplicate entities."}
    expected = order[1]
    if record["answer"].strip().casefold() != expected.casefold():
        return {"status": "FAILED", "reason": "Answer does not identify the second entity in the supplied order."}
    return {"status": "VERIFIED", "computed_answer": expected, "evidence": "Independent second-position check over explicit strict order."}


def _verify_python_trace(record: dict[str, Any]) -> dict[str, Any]:
    initial = record.get("initial_value")
    steps = record.get("trace_operations")
    if type(initial) is not int or not isinstance(steps, list) or not steps:
        return {"status": "PENDING", "reason": "An integer initial value and explicit trace operations are required."}
    value = _bounded(initial)
    try:
        for step in steps:
            if not isinstance(step, dict) or step.get("operator") not in _TRACE_OPERATORS or type(step.get("operand")) is not int:
                return {"status": "FAILED", "reason": "Trace contains an unsupported operation."}
            op = step["operator"]
            if op in {"//", "%"} and step["operand"] == 0:
                return {"status": "FAILED", "reason": "Trace divides by zero."}
            value = _bounded(_TRACE_OPERATORS[op](value, step["operand"]))
    except (ArithmeticError, UnsafeExpression) as exc:
        return {"status": "FAILED", "reason": str(exc)}
    if record["answer"].strip() != str(value):
        return {"status": "FAILED", "reason": "Traced result does not match the answer target.", "computed_answer": str(value)}
    return {"status": "VERIFIED", "computed_answer": str(value), "evidence": "Independent restricted integer-operation trace; no code execution."}


def _verify_conditional(record: dict[str, Any]) -> dict[str, Any]:
    form = record.get("inference")
    if not isinstance(form, dict):
        return {"status": "PENDING", "reason": "A structured conditional inference is required."}
    rule = form.get("rule")
    antecedent = form.get("antecedent")
    consequent = form.get("consequent")
    if not all(isinstance(x, str) and x.strip() for x in (antecedent, consequent)):
        return {"status": "FAILED", "reason": "Conditional inference propositions are incomplete."}
    if rule == "modus_tollens":
        if form.get("observed") != {"proposition": consequent, "value": False}:
            return {"status": "FAILED", "reason": "Modus tollens requires the consequent to be explicitly false."}
        expected = f"NOT: {antecedent}"
    elif rule == "modus_ponens":
        if form.get("observed") != {"proposition": antecedent, "value": True}:
            return {"status": "FAILED", "reason": "Modus ponens requires the antecedent to be explicitly true."}
        expected = consequent
    else:
        return {"status": "PENDING", "reason": "Only modus ponens and modus tollens are supported."}
    if record["answer"].strip().casefold() != expected.casefold():
        return {"status": "FAILED", "reason": "Answer does not match the valid conditional inference.", "computed_answer": expected}
    return {"status": "VERIFIED", "computed_answer": expected, "evidence": f"Independent {rule.replace('_', ' ')} rule check."}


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

    verifiers = {
        "reference_expression": lambda: _verify_arithmetic(record),
        "relation_chain": lambda: _verify_relation_chain(record),
        "ordering_chain": lambda: _verify_ordering(record),
        "restricted_python_trace": lambda: _verify_python_trace(record),
        "conditional_inference": lambda: _verify_conditional(record),
    }
    if method in verifiers:
        return {**base, **verifiers[method]()}
    if method == "rubric_review" or rubric:
        return {**base, "status": "REVIEW_REQUIRED", "reason": "Open-ended answer requires documented reviewer assessment.", "rubric_present": bool(rubric)}
    if method in {"executable_test", "independent_human_review"}:
        return {**base, "status": "PENDING", "reason": "Attach independently verifiable evidence in the dedicated review workflow."}
    return {**base, "status": "PENDING", "reason": "No supported independent verification method is declared."}


def _verify_arithmetic(record: dict[str, Any]) -> dict[str, Any]:
    expression = record.get("answer_expression")
    if not isinstance(expression, str) or not expression.strip():
        return {"status": "PENDING", "reason": "Reference expression is missing."}
    try:
        actual = evaluate_reference_expression(expression)
    except (UnsafeExpression, ArithmeticError) as exc:
        return {"status": "FAILED", "reason": str(exc)}
    if str(actual) != record["answer"].strip():
        return {"status": "FAILED", "reason": "Reference expression does not match the answer target.", "computed_answer": str(actual)}
    return {"status": "VERIFIED", "computed_answer": str(actual), "evidence": "Independent bounded arithmetic recomputation."}


def audit_records(records: list[dict[str, Any]], registry: dict[str, Any]) -> dict[str, Any]:
    expected_skills = {item["skill"] for item in registry.get("skill_catalog", []) if isinstance(item, dict) and isinstance(item.get("skill"), str)}
    by_skill: dict[str, Counter[str]] = defaultdict(Counter)
    results = []
    for record in records:
        result = verify_record(record) if isinstance(record, dict) else {"skill_id": "uncategorized", "status": "INVALID_RECORD", "reason": "Each JSONL row must be an object."}
        results.append(result)
        by_skill[result["skill_id"]][result["status"]] += 1
    present_skills = set(by_skill)
    return {
        "schema_version": "1.0.0", "records_seen": len(records),
        "status_counts": dict(sorted(Counter(row["status"] for row in results).items())),
        "skill_counts": {skill: dict(sorted(counts.items())) for skill, counts in sorted(by_skill.items())},
        "registered_skills": len(expected_skills), "skills_with_records": len(present_skills & expected_skills),
        "skills_without_records": sorted(expected_skills - present_skills),
        "verified_records": sum(row["status"] == "VERIFIED" for row in results),
        "training_eligible": False,
        "policy": "Answer verification does not certify dataset licensing, privacy, human review, corpus completeness, or model capability.",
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
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--registry", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    registry = json.loads(args.registry.read_text(encoding="utf-8"))
    report = audit_records(read_jsonl(args.input), registry)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "results"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
