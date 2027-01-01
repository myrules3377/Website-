from own_model.curated_coding_seed_bank import BANK, build_seed_bank
import ast


def test_curated_seed_bank_has_five_distinct_tasks_per_coding_skill():
    rows = build_seed_bank()
    assert len(BANK) == 12
    assert len(rows) == 60
    assert all(len(cases) == 5 for cases in BANK.values())
    assert len({row["task_id"] for row in rows}) == 60
    assert all(row["source_type"] == "project-authored-synthetic" for row in rows)
    assert all(row["license"] == "CC0-1.0" for row in rows)
    assert {row["category"] for row in rows} == set(BANK)


def test_curated_python_solutions_parse_and_sql_is_read_only_select():
    rows = build_seed_bank()
    for row in rows:
        if row["solution_language"] == "python":
            ast.parse(row["solution"])
        else:
            assert row["solution"].lstrip().upper().startswith("SELECT ")


def test_all_curated_python_examples_execute_and_match_expected_output():
    import contextlib
    import io

    for row in build_seed_bank():
        if row["solution_language"] != "python":
            continue
        output = io.StringIO()
        namespace = {"__name__": "__main__"}
        with contextlib.redirect_stdout(output):
            exec(compile(row["solution"], "<curated-seed>", "exec"), namespace, namespace)
        assert output.getvalue().strip() == row["expected_answer"], row["task_id"]
