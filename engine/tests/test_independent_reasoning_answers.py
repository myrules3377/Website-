from __future__ import annotations

import json
from pathlib import Path

from own_model.answer_verification import verify_record


def _packets():
    fixture = (
        Path(__file__).parents[1]
        / "own_model"
        / "benchmarks"
        / "independent_reasoning_answer_packets.jsonl"
    )
    return [json.loads(line) for line in fixture.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_all_independent_reasoning_benchmark_answers_have_deterministic_proof():
    rows = _packets()
    assert len(rows) == 13
    results = [verify_record(row) for row in rows]
    assert all(result["status"] == "VERIFIED" for result in results)
    assert [result["computed_answer"] for result in results] == [
        "76", "79", "71", "artist", "plant", "Mina", "29",
        "NOT: a valid key is inserted", "A key", "bright", "33", "35", "animal",
    ]
    assert all(result.get("evidence") for result in results)


def test_invalid_relation_chain_is_rejected():
    row = next(x for x in _packets() if x["verification_method"] == "relation_chain")
    row["answer"] = "unrelated"
    assert verify_record(row)["status"] == "FAILED"


def test_invalid_ordering_answer_is_rejected():
    row = next(x for x in _packets() if x["verification_method"] == "ordering_chain")
    row["answer"] = "Ayan"
    assert verify_record(row)["status"] == "FAILED"


def test_invalid_python_trace_answer_is_rejected():
    row = next(x for x in _packets() if x["verification_method"] == "restricted_python_trace")
    row["answer"] = "30"
    result = verify_record(row)
    assert result["status"] == "FAILED"
    assert result["computed_answer"] == "29"


def test_invalid_conditional_inference_is_rejected():
    row = next(x for x in _packets() if x["verification_method"] == "conditional_inference")
    row["inference"]["observed"]["value"] = True
    assert verify_record(row)["status"] == "FAILED"


def test_arbitrary_code_is_not_executed():
    row = next(x for x in _packets() if x["verification_method"] == "restricted_python_trace")
    row["python_code"] = "__import__('os').system('echo unsafe')"
    assert verify_record(row)["status"] == "VERIFIED"
