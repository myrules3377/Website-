from collections import Counter

from own_model.python_functions_expansion_200_seed_bank import CASES, MODES, build_examples


def test_generates_255_unique_python_function_examples():
    rows = build_examples()
    assert len(CASES) == 51
    assert len(MODES) == 5
    assert len(rows) == 255
    assert len({row["task_id"] for row in rows}) == 255


def test_examples_have_project_authored_cc0_provenance_and_contracts():
    for row in build_examples():
        assert row["category"] == "python-functions"
        assert row["prompt"] and row["solution"] and row["expected_answer"]
        assert row["text"].startswith("Category: python-functions\n")
        assert row["source_type"] == "project-authored-synthetic"
        assert row["license"] == "CC0-1.0"
        assert row["source"]
        assert row["task_mode"].startswith("python-function-")


def test_each_contract_has_all_five_distinct_learning_modes():
    rows = build_examples()
    counts = Counter(row["dimension"] for row in rows)
    assert set(counts.values()) == {5}
    assert {row["task_mode"] for row in rows} == {
        "python-function-implementation",
        "python-function-debugging",
        "python-function-testing",
        "python-function-refactoring",
        "python-function-complexity",
    }


def test_contracts_cover_distinct_function_problems():
    assert len({case[0] for case in CASES}) == 51
    assert len({case[1] for case in CASES}) == 51
