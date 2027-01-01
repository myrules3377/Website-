from collections import Counter
from own_model.self_verification_500_seed_bank import SCENARIOS, METHODS, build_seed_bank

def test_exactly_500_unique_self_verification_examples():
    rows=build_seed_bank()
    assert len(rows)==500
    assert len({r["task_id"] for r in rows})==500
    assert set(Counter(r["category"] for r in rows).items())=={("self-verification",500)}

def test_fifty_scenarios_crossed_with_ten_verification_methods():
    rows=build_seed_bank()
    assert len(SCENARIOS)==50
    assert len(METHODS)==10
    assert len({r["scenario"] for r in rows})==50
    assert len({r["verification_method"] for r in rows})==10
    assert all(sum(1 for r in rows if r["scenario"]==s[0])==10 for s in SCENARIOS)
    assert all(sum(1 for r in rows if r["verification_method"]==m[0])==50 for m in METHODS)

def test_schema_provenance_and_independent_reasoning_fields():
    rows=build_seed_bank()
    assert all(r["text"].startswith("Category: self-verification\n") for r in rows)
    assert all(r["task_mode"]=="independent-self-verification" for r in rows)
    assert all(r["prompt"] and r["solution"] and r["expected_answer"] and r["explanation"] for r in rows)
    assert all(r["source_type"]=="project-authored-synthetic" and r["license"]=="CC0-1.0" for r in rows)
    assert all("independent" in r["prompt"].lower() or "verification" in r["prompt"].lower() for r in rows)
