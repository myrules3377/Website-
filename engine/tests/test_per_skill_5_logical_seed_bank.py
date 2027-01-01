from collections import Counter
from own_model.per_skill_5_logical_seed_bank import SKILL_FOCUS, build_seed_bank

def test_exactly_five_new_logical_examples_for_every_skill():
    rows = build_seed_bank()
    counts = Counter(row["category"] for row in rows)
    assert len(SKILL_FOCUS) == 24
    assert len(rows) == 120
    assert set(counts.values()) == {5}
    assert len({row["task_id"] for row in rows}) == 120

def test_examples_have_logical_cases_and_checkable_contracts():
    rows = build_seed_bank()
    assert {row["scenario"] for row in rows} == {"boundary", "conflict", "failure", "duplicate", "evidence"}
    assert all(row["task_mode"] == "logical-reasoning" for row in rows)
    assert all(row["prompt"] and row["solution"] and row["expected_answer"] and row["explanation"] for row in rows)
    assert all(row["source_type"] == "project-authored-synthetic" for row in rows)
    assert all(row["license"] == "CC0-1.0" for row in rows)

def test_all_skills_have_skill_specific_focus_and_locale():
    rows = build_seed_bank()
    assert all(row["dimension"] == SKILL_FOCUS[row["category"]] for row in rows)
    assert all(row["locale"] == "roman-ur" for row in rows if row["category"] == "multi-step-arithmetic-roman-urdu")
    assert all(row["locale"] == "ur" for row in rows if row["category"] == "multi-step-arithmetic-urdu")


def test_text_records_expose_category_header_for_quota_audit():
    rows = build_seed_bank()
    assert all(row["text"].startswith(f"Category: {row['category']}\\n") for row in rows)
