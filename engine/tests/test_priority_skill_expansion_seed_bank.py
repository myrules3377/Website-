from own_model.priority_skill_expansion_seed_bank import BANK, build_seed_bank
import ast
import contextlib
import io

def test_priority_expansion_has_three_distinct_examples_for_all_19_priority_skills():
    rows = build_seed_bank()
    assert len(BANK) == 19
    assert len(rows) == 57
    assert all(len(items) == 3 for items in BANK.values())
    assert len({row["task_id"] for row in rows}) == 57
    assert all(row["source_type"] == "project-authored-synthetic" for row in rows)
    assert all(row["license"] == "CC0-1.0" for row in rows)
    assert sum(row["solution_language"] in ("python", "sql") for row in rows) == 36

def test_every_python_solution_executes_and_matches_expected_output():
    for row in build_seed_bank():
        if row["solution_language"] != "python":
            continue
        output = io.StringIO()
        namespace = {"__name__": "__main__"}
        with contextlib.redirect_stdout(output):
            exec(compile(row["solution"], "<priority-seed>", "exec"), namespace, namespace)
        assert output.getvalue().strip() == row["expected_answer"], row["task_id"]
