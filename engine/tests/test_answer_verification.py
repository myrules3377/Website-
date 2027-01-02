from __future__ import annotations

import pytest

from own_model.answer_verification import (
    UnsafeExpression,
    audit_records,
    evaluate_reference_expression,
    verify_record,
)


def packet(**overrides):
    row = {
        "skill_id": "english-arithmetic",
        "prompt": "What is 8 + 4?",
        "answer": "12",
        "explanation": "Add 8 and 4 to get 12.",
        "verification_method": "reference_expression",
        "answer_expression": "8 + 4",
    }
    row.update(overrides)
    return row


@pytest.mark.parametrize(
    ("expression", "expected"),
    [("8 + 4", 12), ("(9 + 3) * 2 - 5", 19), ("-7 + 10", 3), ("17 // 5", 3), ("17 % 5", 2)],
)
def test_safe_reference_arithmetic(expression, expected):
    assert evaluate_reference_expression(expression) == expected


@pytest.mark.parametrize(
    "expression",
    ["__import__('os').system('echo unsafe')", "2 ** 1000", "1 / 0", "x + 1", "True + 1", "1 / 0"],
)
def test_rejects_unsafe_or_unsupported_expression(expression):
    with pytest.raises(UnsafeExpression):
        evaluate_reference_expression(expression)


def test_reference_answer_is_verified_only_after_recomputation():
    result = verify_record(packet())
    assert result["status"] == "VERIFIED"
    assert result["computed_answer"] == "12"


def test_wrong_answer_fails():
    result = verify_record(packet(answer="13"))
    assert result["status"] == "FAILED"
    assert result["computed_answer"] == "12"


def test_missing_explanation_is_not_verified():
    assert verify_record(packet(explanation=""))["status"] == "MISSING_EXPLANATION"


def test_rubric_based_answer_requires_review():
    result = verify_record(packet(verification_method="rubric_review", rubric="Must cover edge cases."))
    assert result["status"] == "REVIEW_REQUIRED"


def test_code_execution_is_not_claimed_by_this_validator():
    result = verify_record(packet(verification_method="executable_test"))
    assert result["status"] == "PENDING"


def test_audit_reports_skill_gaps_and_never_approves_training():
    registry = {"skill_catalog": [{"skill": "english-arithmetic"}, {"skill": "api-design"}]}
    report = audit_records([packet()], registry)
    assert report["verified_records"] == 1
    assert report["skills_with_records"] == 1
    assert report["skills_without_records"] == ["api-design"]
    assert report["training_eligible"] is False


def test_all_21_remaining_skill_contract_packets_verify():
    import json
    from pathlib import Path

    packet_path = (
        Path(__file__).resolve().parents[1]
        / "own_model" / "benchmarks" / "comprehensive_skill_answer_packets.jsonl"
    )
    records = [json.loads(line) for line in packet_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(records) == 21
    results = [verify_record(row) for row in records]
    assert all(row["status"] == "VERIFIED" for row in results), results
    assert len({row["skill_id"] for row in results}) == 21


def test_skill_contract_packet_rejects_tampered_answer():
    import json
    from pathlib import Path

    packet_path = (
        Path(__file__).resolve().parents[1]
        / "own_model" / "benchmarks" / "comprehensive_skill_answer_packets.jsonl"
    )
    record = json.loads(packet_path.read_text(encoding="utf-8").splitlines()[0])
    record["answer"] = "{}"
    assert verify_record(record)["status"] == "FAILED"
