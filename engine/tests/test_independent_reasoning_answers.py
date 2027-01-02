from __future__ import annotations

import json
from pathlib import Path

from own_model.answer_verification import verify_record


def test_independent_reasoning_arithmetic_packets_have_verified_targets():
    fixture = (
        Path(__file__).parents[1]
        / "own_model"
        / "benchmarks"
        / "independent_reasoning_answer_packets.jsonl"
    )
    rows = [json.loads(line) for line in fixture.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 3
    results = [verify_record(row) for row in rows]
    assert [row["status"] for row in results] == ["VERIFIED"] * 3
    assert [row["computed_answer"] for row in results] == ["76", "79", "71"]
    assert all(row["explanation"].strip() for row in rows)
