from collections import Counter
from own_model.python_functions_expansion_10000_seed_bank import (
    DOMAINS, MODES, OPERATIONS, VERSION, build_examples,
)

def test_generates_exactly_10000_unique_examples():
    rows = build_examples()
    assert len(DOMAINS) == 25
    assert len(OPERATIONS) == 10
    assert len(MODES) == 40
    assert len(rows) == 10_000
    assert len({row["task_id"] for row in rows}) == 10_000

def test_every_contract_has_forty_distinct_task_modes():
    rows = build_examples()
    counts = Counter(row["dimension"] for row in rows)
    assert len(counts) == 250
    assert set(counts.values()) == {40}
    for dimension in counts:
        modes = {row["task_mode"] for row in rows if row["dimension"] == dimension}
        assert len(modes) == 40

def test_examples_are_new_vs_all_previous_python_function_batches():
    from own_model.python_functions_expansion_3000_seed_bank import build_examples as old_3000
    from own_model.python_functions_expansion_2200_seed_bank import build_examples as old_2200
    from own_model.python_functions_expansion_1500_seed_bank import build_examples as old_1500
    from own_model.python_functions_expansion_1000_seed_bank import build_examples as old_1000
    from own_model.python_functions_expansion_200_seed_bank import build_examples as old_200
    from own_model.python_functions_minimum_seed_bank import build_seed_bank
    new_ids = {row["task_id"] for row in build_examples()}
    old_ids = (
        {row["task_id"] for row in old_3000()}
        | {row["task_id"] for row in old_2200()}
        | {row["task_id"] for row in old_1500()}
        | {row["task_id"] for row in old_1000()}
        | {row["task_id"] for row in old_200()}
        | {row["task_id"] for row in build_seed_bank()}
    )
    assert len(new_ids) == 10_000
    assert not (new_ids & old_ids)

def test_quality_contract_and_provenance_fields():
    for row in build_examples():
        assert row["category"] == "python-functions"
        assert row["prompt"] and row["solution"] and row["expected_answer"]
        assert row["dimension"] in {f"{op}_{domain[0]}" for domain in DOMAINS for op, _, _ in OPERATIONS}
        assert row["source_type"] == "project-authored-synthetic"
        assert row["license"] == "CC0-1.0"
        assert row["generator_version"] == VERSION
        assert len(row["prompt"]) > 250
        assert len(row["expected_answer"]) > 100
