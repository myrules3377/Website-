from own_model.advanced_verification_seed_bank import BANK, build_seed_bank
import ast
import contextlib
import io


def test_three_advanced_skills_have_five_unique_project_authored_examples_each():
    rows = build_seed_bank()
    assert set(BANK) == {"mutation-testing", "fault-injection", "self-verification"}
    assert len(rows) == 15
    assert all(len(examples) == 5 for examples in BANK.values())
    assert len({row["task_id"] for row in rows}) == 15
    assert all(row["source_type"] == "project-authored-synthetic" for row in rows)
    assert all(row["license"] == "CC0-1.0" for row in rows)


def test_all_advanced_verification_solutions_execute_and_match_expected_output():
    for row in build_seed_bank():
        ast.parse(row["solution"])
        output = io.StringIO()
        namespace = {"__name__": "__main__"}
        with contextlib.redirect_stdout(output):
            exec(compile(row["solution"], "<advanced-verification-seed>", "exec"), namespace, namespace)
        assert output.getvalue().strip() == row["expected_answer"], row["task_id"]
