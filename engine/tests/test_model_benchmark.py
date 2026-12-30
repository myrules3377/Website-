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


def test_load_tasks_preserves_locale_and_reasoning_category(tmp_path):
    source = tmp_path / "tasks.jsonl"
    source.write_text(
        '{"prompt":"2 + 2?","locale":"en","category":"reasoning","expected_contains":["4"]}\n',
        encoding="utf-8",
    )
    task = load_tasks(source)[0]
    assert task["locale"] == "en"
    assert task["category"] == "reasoning"
    assert task["expected_contains"] == ["4"]


def test_repository_multilingual_reasoning_suite_has_multiple_languages_and_categories():
    from pathlib import Path
    suite = Path(__file__).parents[1] / "own_model" / "benchmarks" / "multilingual_reasoning.jsonl"
    tasks = load_tasks(suite)
    assert len(tasks) >= 10
    assert {"en", "ur", "roman-ur", "code"}.issubset({task["locale"] for task in tasks})
    assert {"reasoning", "language-understanding", "coding"}.issubset({task["category"] for task in tasks})


def test_expected_markers_must_appear_in_generated_completion_not_prompt():
    result = score_output(
        "text", "What is 17 + 25? Answer: 42", ["42"], generated_text=""
    )
    assert result["expected_markers_passed"] is False
    assert result["passed"] is False
