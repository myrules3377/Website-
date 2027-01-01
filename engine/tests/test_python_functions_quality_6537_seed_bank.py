from collections import Counter
from own_model.python_functions_quality_6537_seed_bank import (
    DOMAINS, EDGE_CASES, OPERATIONS, TASKS, TARGET, VERSION, build_examples,
)

def test_generates_exact_minimum_with_unique_ids():
    rows = build_examples()
    assert len(rows) == TARGET == 6_537
    assert len({row["task_id"] for row in rows}) == TARGET

def test_examples_cover_multiple_contract_dimensions_and_modes():
    rows = build_examples()
    assert len(DOMAINS) >= 15
    assert len(OPERATIONS) >= 10
    assert len(TASKS) >= 12
    assert len(EDGE_CASES) >= 10
    assert len({row["dimension"] for row in rows}) >= 100
    assert len({row["task_mode"] for row in rows}) >= 12

def test_metadata_and_quality_obligations_are_present():
    for row in build_examples():
        assert row["category"] == "python-functions"
        assert row["prompt"] and row["solution"] and row["expected_answer"]
        assert "Contract:" in row["prompt"]
        assert "executable assertions" in row["expected_answer"]
        assert row["source_type"] == "project-authored-synthetic"
        assert row["source"].startswith("MY OWN VIP")
        assert row["license"] == "CC0-1.0"
        assert row["generator_version"] == VERSION
        assert len(row["prompt"]) > 250
        assert len(row["solution"]) > 250
