from own_model.python_functions_minimum_seed_bank import build_seed_bank

def test_exactly_five_unique_python_function_examples():
    rows = build_seed_bank()
    assert len(rows) == 5
    assert len({row["task_id"] for row in rows}) == 5
    assert {row["category"] for row in rows} == {"python-functions"}

def test_examples_have_complete_contract_and_provenance():
    rows = build_seed_bank()
    for row in rows:
        assert row["prompt"] and row["solution"] and row["expected_answer"] and row["explanation"]
        assert row["text"].startswith("Category: python-functions\n")
        assert row["source_type"] == "project-authored-synthetic"
        assert row["license"] == "CC0-1.0"
        assert row["task_mode"] == "python-function-implementation"

def test_cases_cover_distinct_function_design_dimensions():
    rows = build_seed_bank()
    assert {row["scenario"] for row in rows} == {
        "stable_grouping", "safe_integer_parser", "bounded_chunking",
        "atomic_mapping_update", "retry_policy_function"
    }
