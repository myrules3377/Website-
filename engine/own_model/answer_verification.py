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


def _verify_skill_contract(record: dict[str, Any]) -> dict[str, Any]:
    """Verify bounded, deterministic skill micro-contracts; not general capability."""
    import csv
    import io
    import json

    spec = record.get("contract")
    if not isinstance(spec, dict) or not isinstance(spec.get("input"), dict):
        return {"status": "PENDING", "reason": "Structured contract input is missing."}
    op, data = spec.get("operation"), spec["input"]
    try:
        if op == "sql_data_modeling":
            entities = data["entities"]
            parent, child, fk = data["relationship"]
            expected = {"tables": entities, "primary_keys": {name: "id" for name in entities},
                        "foreign_key": {"table": child, "column": fk, "references": f"{parent}.id"}}
        elif op == "state_machines":
            matches = [t for t in data["transitions"] if t["from"] == data["state"] and t["event"] == data["event"]]
            expected = {"next_state": matches[0]["to"] if len(matches) == 1 else "REJECT"}
        elif op == "file_processing":
            rows = list(csv.reader(io.StringIO(data["csv"])))
            header, values = rows[0], rows[1:]
            expected = {"records": [dict(zip(header, row)) for row in values if len(row) == len(header)],
                        "rejected_rows": sum(len(row) != len(header) for row in values)}
        elif op == "api_design":
            expected = {"method": data["method"], "path": f"/{data['resource']}",
                        "status": 401 if not data["authenticated"] else (400 if not data["valid"] else 200),
                        "idempotent": data["method"] in {"GET", "PUT", "DELETE"} or bool(data.get("idempotency_key"))}
        elif op == "plugin_architecture":
            denied = sorted(set(data["requested_permissions"]) - set(data["allowed_permissions"]))
            expected = {"status": "REJECT" if denied else "ACCEPT", "denied_permissions": denied}
        elif op == "multi_picker_maker":
            options = data["options"]
            selected = [x for x in data["selected"] if x in options]
            visible = [x for x in options if data["query"].casefold() in x.casefold()]
            expected = {"selected": selected, "visible": visible, "selected_count": len(selected)}
        elif op == "tool_use_self_correction_loop":
            matches = [x["name"] for x in data["tools"] if data["required_capability"] in x["capabilities"]]
            expected = {"tool": matches[0] if matches else None, "available": bool(matches)}
        elif op == "autonomous_task_completion_loop":
            tasks = data["tasks"]
            remaining = {x["id"]: set(x["depends_on"]) for x in tasks}
            order = []
            while remaining:
                ready = sorted(k for k, deps in remaining.items() if deps.issubset(set(order)))
                if not ready:
                    break
                for key in ready:
                    order.append(key)
                    del remaining[key]
            expected = {"execution_order": order, "blocked": sorted(remaining), "complete": not remaining}
        elif op == "goal_driven_execution_verification":
            checks = {k: data["actual"].get(k, 0) >= v for k, v in data["minimum"].items()}
            expected = {"checks": checks, "passed": all(checks.values())}
        elif op == "expressive_formatting_rich_media_styling":
            blocks = data["blocks"]
            expected = {"heading_order": [b["text"] for b in blocks if b["type"] == "heading"],
                        "paragraph_count": sum(b["type"] == "paragraph" for b in blocks),
                        "image_alt_complete": all(bool(b.get("alt")) for b in blocks if b["type"] == "image")}
        elif op == "algorithms":
            values, target = data["sorted_values"], data["target"]
            lo, hi, found = 0, len(values) - 1, -1
            while lo <= hi:
                mid = (lo + hi) // 2
                if values[mid] == target:
                    found = mid
                    break
                if values[mid] < target:
                    lo = mid + 1
                else:
                    hi = mid - 1
            expected = {"index": found, "comparisons_upper_bound": (len(values).bit_length())}
        elif op == "data_structures":
            queue = list(data["initial"])
            outputs = []
            for action in data["operations"]:
                if action["op"] == "enqueue":
                    queue.append(action["value"])
                elif action["op"] == "dequeue":
                    outputs.append(queue.pop(0) if queue else None)
            expected = {"dequeued": outputs, "remaining": queue}
        elif op == "unit_testing":
            results = [{"name": c["name"], "passed": c["actual"] == c["expected"]} for c in data["cases"]]
            expected = {"results": results, "all_passed": all(x["passed"] for x in results)}
        elif op == "code_review":
            findings = sorted(data["findings"], key=lambda x: ({"critical": 0, "high": 1, "medium": 2, "low": 3}.get(x["severity"], 4), x["line"]))
            expected = {"findings": findings, "blocking_count": sum(x["severity"] in {"critical", "high"} for x in findings)}
        elif op == "software_design":
            deps = {x["component"]: set(x["depends_on"]) for x in data["components"]}
            order = []
            while deps:
                ready = sorted(k for k, v in deps.items() if v.issubset(set(order)))
                if not ready:
                    break
                for key in ready:
                    order.append(key)
                    del deps[key]
            expected = {"dependency_order": order, "has_cycle": bool(deps)}
        elif op == "mutation_testing":
            killed = sum(bool(x["killed"]) for x in data["mutants"])
            total = len(data["mutants"])
            score = round(100 * killed / total, 2) if total else 0.0
            expected = {"killed": killed, "total": total, "score_percent": int(score) if score.is_integer() else score}
        elif op == "large_code_generation":
            required = set(data["required_modules"])
            present = set(data["generated_modules"])
            coverage = round(100 * len(required & present) / len(required), 2) if required else 100.0
            expected = {"missing_modules": sorted(required - present), "coverage_percent": int(coverage) if coverage.is_integer() else coverage}
        elif op == "fault_injection":
            retries = min(data["transient_failures"], data["max_retries"])
            expected = {"attempts": retries + 1, "recovered": data["transient_failures"] <= data["max_retries"],
                        "final_state": "SUCCESS" if data["transient_failures"] <= data["max_retries"] else "FAILED"}
        elif op == "self_verification":
            checks = [{"name": c["name"], "passed": c["observed"] == c["expected"]} for c in data["checks"]]
            expected = {"checks": checks, "passed": all(x["passed"] for x in checks)}
        elif op == "empathetic_conversational_tone":
            response = data["response"].casefold()
            expected = {"acknowledges_feeling": data["acknowledgement"].casefold() in response,
                        "offers_practical_help": data["help_offer"].casefold() in response,
                        "avoids_unverified_promise": data["forbidden_promise"].casefold() not in response}
            expected["passed"] = all(expected.values())
        elif op == "active_listening_follow_up_flow":
            response = data["response"]
            expected = {"reflects_preference": data["preference"].casefold() in response.casefold(),
                        "question_count": response.count("?"),
                        "asks_exactly_one_question": response.count("?") == 1}
            expected["passed"] = expected["reflects_preference"] and expected["asks_exactly_one_question"]
        else:
            return {"status": "PENDING", "reason": "Unsupported structured skill contract."}
        actual = record["answer"]
        canonical = json.dumps(expected, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if actual != canonical:
            return {"status": "FAILED", "reason": "Answer differs from independently computed contract result.",
                    "computed_answer": canonical}
        return {"status": "VERIFIED", "computed_answer": canonical,
                "evidence": f"Independent deterministic contract oracle: {op}."}
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError) as exc:
        return {"status": "FAILED", "reason": f"Invalid contract input: {type(exc).__name__}."}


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
        "structured_skill_contract": lambda: _verify_skill_contract(record),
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
