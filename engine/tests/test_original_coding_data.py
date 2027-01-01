from own_model.original_coding_data import CATEGORIES, _semantic_check_generated, generate_examples, validate_record


def test_original_coding_generator_is_deterministic_balanced_and_unique():
    first = generate_examples(12, seed=20270101)
    second = generate_examples(12, seed=20270101)
    assert first == second
    assert len(first) == len(CATEGORIES) * 12
    assert len({row["task_id"] for row in first}) == len(first)
    assert {row["category"] for row in first} == set(CATEGORIES)
    assert all(row["license"] == "CC0-1.0" for row in first)
    assert all(row["source_type"] == "project-authored-synthetic" for row in first)


def test_original_coding_examples_have_valid_solutions_and_three_locales():
    rows = generate_examples(15, seed=42)
    assert {row["locale"] for row in rows} == {"en", "roman-ur", "ur"}
    assert all(validate_record(row) == [] for row in rows)
    assert sum(row["solution_language"] == "python" for row in rows) > 0
    assert sum(row["solution_language"] == "sql" for row in rows) == 15


def test_validator_rejects_external_provenance_and_unsafe_sql():
    row = generate_examples(3, seed=99)[0].copy()
    row["license"] = "MIT"
    assert "provenance_policy_mismatch" in validate_record(row)
    sql = next(item for item in generate_examples(3, seed=99) if item["solution_language"] == "sql").copy()
    sql["solution"] = "DROP TABLE orders;"
    assert "sql_not_read_only_select" in validate_record(sql)

def test_advanced_original_curriculum_covers_architecture_and_workflows():
    rows = generate_examples(9, seed=20270102)
    advanced = {"state-machines", "file-processing", "api-design", "plugin-architecture"}
    assert advanced.issubset({row["category"] for row in rows})
    assert all(validate_record(row) == [] for row in rows)


def test_generated_python_reference_solutions_execute_and_match_expected_answers():
    rows = generate_examples(9, seed=20270103)
    python_rows = [row for row in rows if row["solution_language"] == "python"]
    sql_rows = [row for row in rows if row["solution_language"] == "sql"]
    assert len(python_rows) == 99
    assert len(sql_rows) == 9
    assert all(_semantic_check_generated(row) for row in rows)


def test_semantic_check_rejects_a_wrong_expected_answer():
    row = next(
        item for item in generate_examples(3, seed=20270104)
        if item["category"] == "python-functions"
    ).copy()
    row["expected_answer"] = "not-the-calculated-result"
    assert not _semantic_check_generated(row)
