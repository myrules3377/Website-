from collections import Counter
from own_model.python_functions_expansion_2200_seed_bank import CASES, MODES, build_examples

def test_generates_exactly_2200_unique_examples():
    rows=build_examples()
    assert len(CASES)==110 and len(MODES)==20
    assert len(rows)==2200
    assert len({r["task_id"] for r in rows})==2200

def test_every_new_contract_has_twenty_modes():
    counts=Counter(r["dimension"] for r in build_examples())
    assert len(counts)==110 and set(counts.values())=={20}

def test_contracts_are_new_and_not_in_previous_batch():
    from own_model.python_functions_expansion_1500_seed_bank import CASES as previous
    assert not ({r[0] for r in CASES} & {r[0] for r in previous})

def test_required_content_and_provenance():
    for r in build_examples():
        assert r["category"]=="python-functions" and r["prompt"] and r["solution"] and r["expected_answer"]
        assert r["source_type"]=="project-authored-synthetic" and r["license"]=="CC0-1.0"
        assert r["generator_version"]=="1.0.0-python-functions-2200"
