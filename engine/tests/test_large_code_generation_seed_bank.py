from own_model.large_code_generation_seed_bank import build_seed_bank

def test_exactly_100_unique_large_code_generation_prompts():
    rows = build_seed_bank()
    assert len(rows) == 100
    assert len({row["task_id"] for row in rows}) == 100
    assert all(row["category"] == "large-code-generation" for row in rows)
    assert all(row["source_type"] == "project-authored-synthetic" for row in rows)
    assert all(row["license"] == "CC0-1.0" for row in rows)
    assert all("5,000 lines" in row["prompt"] for row in rows)
    assert all("complete" in row["prompt"].lower() and "tests" in row["prompt"].lower() for row in rows)

def test_prompts_cover_ten_project_types_and_ten_delivery_dimensions():
    rows = build_seed_bank()
    assert len({row["explanation"] for row in rows}) == 10
    assert len({row["prompt"].split("Delivery emphasis: ", 1)[1].split(".", 1)[0] for row in rows}) == 10