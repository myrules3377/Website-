from collections import Counter
from own_model.python_functions_expansion_1500_seed_bank import CASES, MODES, build_examples

def test_generates_exactly_1500_unique_examples():
    rows=build_examples()
    assert len(CASES)==75 and len(MODES)==20
    assert len(rows)==1500
    assert len({r["task_id"] for r in rows})==1500

def test_every_contract_has_twenty_modes():
    counts=Counter(r["dimension"] for r in build_examples())
    assert len(counts)==75 and set(counts.values())=={20}

def test_required_content_and_provenance():
    for r in build_examples():
        assert r["category"]=="python-functions"
        assert r["prompt"] and r["solution"] and r["expected_answer"]
        assert r["source_type"]=="project-authored-synthetic"
        assert r["license"]=="CC0-1.0"
        assert r["generator_version"]=="1.0.0-python-functions-1500"
