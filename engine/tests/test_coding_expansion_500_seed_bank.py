from collections import Counter
from own_model.coding_expansion_500_seed_bank import ARCHETYPES, build_seed_bank

def test_exactly_500_unique_original_coding_examples():
    rows = build_seed_bank()
    assert len(rows) == 500
    assert len({row["task_id"] for row in rows}) == 500
    assert all(row["category"] in ARCHETYPES for row in rows)
    assert all(row["source_type"] == "project-authored-synthetic" for row in rows)
    assert all(row["license"] == "CC0-1.0" for row in rows)
    assert all(row["prompt"] and row["solution"] and row["expected_answer"] for row in rows)

def test_ten_examples_for_each_of_fifty_archetypes():
    rows = build_seed_bank()
    counts = Counter((row["category"], row["archetype"]) for row in rows)
    assert len(counts) == 50
    assert set(counts.values()) == {10}
    assert len({row["task_mode"] for row in rows}) == 10
