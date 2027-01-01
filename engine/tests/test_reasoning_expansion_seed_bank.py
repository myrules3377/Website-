from own_model.reasoning_expansion_seed_bank import BANK, build_seed_bank

def test_reasoning_expansion_has_five_distinct_authored_examples_per_skill():
    rows = build_seed_bank()
    assert len(BANK) == 7
    assert len(rows) == 35
    assert all(len(cases) == 5 for cases in BANK.values())
    assert len({row["task_id"] for row in rows}) == 35
    assert {row["category"] for row in rows} == set(BANK)
    assert all(row["source_type"] == "project-authored-synthetic" for row in rows)
    assert all(row["license"] == "CC0-1.0" for row in rows)
    assert all(row["prompt"].strip() and row["expected_answer"].strip() for row in rows)

def test_reasoning_expansion_preserves_script_locales():
    rows = build_seed_bank()
    locales = {row["category"]: row["locale"] for row in rows}
    assert locales["multi-step-arithmetic-en"] == "en"
    assert locales["multi-step-arithmetic-roman-urdu"] == "roman-ur"
    assert locales["multi-step-arithmetic-urdu"] == "ur"
