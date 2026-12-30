from own_model.coding_curriculum import records


def test_generated_curriculum_is_diverse_unique_and_provenance_labelled():
    rows = list(records())
    assert len(rows) == 480
    assert {row["language"] for row in rows} == {"python", "javascript", "html", "css"}
    assert len({row["text"] for row in rows}) == len(rows)
    assert all(row["source"] and row["license"] for row in rows)
    assert all(row["text"].startswith(row["prompt"]) for row in rows)


def test_generated_examples_contain_real_code_structures():
    rows = list(records())
    by_language = {
        language: [row for row in rows if row["language"] == language]
        for language in ("python", "javascript", "html", "css")
    }
    assert any("def add_" in row["text"] and "return" in row["text"] for row in by_language["python"])
    assert any("function add" in row["text"] and "return" in row["text"] for row in by_language["javascript"])
    assert any("<ul>" in row["text"] and "<li>" in row["text"] for row in by_language["html"])
    assert any("display: grid" in row["text"] for row in by_language["css"])
