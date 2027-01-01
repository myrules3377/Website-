from collections import Counter
from own_model.python_functions_expansion_1000_seed_bank import CASES, MODES, build_examples

def test_generates_exactly_1000_unique_examples():
    rows=build_examples()
    assert len(CASES)==50 and len(MODES)==20
    assert len(rows)==1000
    assert len({row["task_id"] for row in rows})==1000

def test_each_contract_has_all_twenty_modes():
    counts=Counter(row["dimension"] for row in build_examples())
    assert len(counts)==50 and set(counts.values())=={20}

def test_provenance_and_content_fields():
    for row in build_examples():
        assert row["category"]=="python-functions"
        assert row["prompt"] and row["solution"] and row["expected_answer"]
        assert row["source_type"]=="project-authored-synthetic"
        assert row["license"]=="CC0-1.0"
        assert row["generator_version"]=="1.0.0-python-functions-1000"
