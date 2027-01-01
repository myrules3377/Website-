from collections import Counter
from own_model.per_skill_200_expansion_seed_bank import DIMENSIONS, SCENARIOS, build_seed_bank

def test_exactly_200_new_unique_examples_for_each_policy_skill():
    rows = build_seed_bank()
    counts = Counter(row["category"] for row in rows)
    assert len(DIMENSIONS) == 24
    assert len(rows) == 4800
    assert set(counts.values()) == {200}
    assert len({row["task_id"] for row in rows}) == 4800

def test_every_record_has_skill_specific_content_and_provenance():
    rows = build_seed_bank()
    assert all(row["dimension"] in DIMENSIONS[row["category"]] for row in rows)
    assert all(row["scenario"] in {scenario for scenario, _ in SCENARIOS} for row in rows)
    assert all(row["source_type"] == "project-authored-synthetic" for row in rows)
    assert all(row["license"] == "CC0-1.0" for row in rows)
    assert all(row["prompt"] and row["solution"] and row["expected_answer"] for row in rows)

def test_language_labels_are_correct():
    rows = build_seed_bank()
    assert all(row["locale"] == "roman-ur" for row in rows if row["category"] == "multi-step-arithmetic-roman-urdu")
    assert all(row["locale"] == "ur" for row in rows if row["category"] == "multi-step-arithmetic-urdu")
