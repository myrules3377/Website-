from __future__ import annotations

import json
from pathlib import Path

from own_model.answer_verification import verify_record


def test_independent_reasoning_answer_packets_are_classified_without_false_passes():
    fixture = (
        Path(__file__).parents[1]
        / "own_model"
        / "benchmarks"
        / "independent_reasoning_answer_packets.jsonl"
    )
    rows = [json.loads(line) for line in fixture.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 13
    results = [verify_record(row) for row in rows]

    verified = [result for result in results if result["status"] == "VERIFIED"]
    review_required = [result for result in results if result["status"] == "REVIEW_REQUIRED"]

    assert len(verified) == 5
    assert [result["computed_answer"] for result in verified] == ["76", "79", "71", "33", "35"]
    assert len(review_required) == 8
    assert all(row.get("rubric") for row in rows if row["verification_method"] == "rubric_review")
    assert not any(result["status"] == "VERIFIED" for result in review_required)
