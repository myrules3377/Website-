from own_model.benchmark import load_tasks, score_output


def test_score_output_checks_python_syntax_and_required_markers():
    good = score_output("python", "def add(a, b):\n    return a + b", ["def add", "return a + b"])
    bad = score_output("python", "def add(:", ["def add"])
    missing = score_output("text", "hello", ["required"])
    assert good["passed"] is True
    assert good["syntax_status"] == "passed"
    assert good["executed"] is False
    assert bad["passed"] is False
    assert bad["syntax_status"] == "failed"
    assert missing["expected_markers_passed"] is False


def test_score_output_validates_json_without_execution():
    assert score_output("json", '{"ok": true}')["passed"] is True
    assert score_output("json", '{"ok": }')["passed"] is False


def test_load_tasks_rejects_invalid_records(tmp_path):
    source = tmp_path / "tasks.jsonl"
    source.write_text('{"language":"python"}\n', encoding="utf-8")
    import pytest
    with pytest.raises(ValueError, match="non-empty prompt"):
        load_tasks(source)
