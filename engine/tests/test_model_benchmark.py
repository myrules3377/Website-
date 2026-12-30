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


def test_exact_reasoning_answer_is_extracted_and_normalized():
    from own_model.benchmark import extract_final_answer, score_output
    completion = "Reasoning summary: 12 plus 8 equals 20.\nFinal answer: 20."
    assert extract_final_answer(completion) == "20."
    result = score_output("text", completion, generated_text=completion, expected_answer="20")
    assert result["expected_answer_passed"] is True
    assert result["passed"] is True


def test_exact_reasoning_answer_cannot_be_satisfied_by_prompt_text():
    from own_model.benchmark import score_output
    result = score_output(
        "text", "Question asks for 42.\nFinal answer: 41",
        generated_text="Final answer: 41", expected_answer="42",
    )
    assert result["expected_answer_passed"] is False
    assert result["passed"] is False


def test_repository_five_task_coding_benchmark_uses_completion_markers():
    from pathlib import Path
    suite = Path(__file__).parents[1] / "own_model" / "benchmarks" / "coding_5.jsonl"
    tasks = load_tasks(suite)
    assert len(tasks) == 5
    assert all(task["category"] == "coding" for task in tasks)
    assert all(task["expected_contains"] for task in tasks)
    assert {task["language"] for task in tasks} >= {"python", "javascript", "html", "css"}


def test_task_loader_accepts_exact_expected_answer(tmp_path):
    source = tmp_path / "reasoning.jsonl"
    source.write_text(
        '{"prompt":"Calculate this","category":"arithmetic","locale":"en","expected_answer":"12"}\n',
        encoding="utf-8",
    )
    task = load_tasks(source)[0]
    assert task["expected_answer"] == "12"


def test_python_compiler_rejects_duplicate_function_parameters():
    invalid = "def clamp(value, low, low, high):\n    return max(low, min(high, value))"
    result = score_output("python", invalid, ["def clamp", "return"])
    assert result["passed"] is False
    assert result["syntax_status"] == "failed"
    assert "duplicate argument" in result["syntax_error"]


def test_html_validator_rejects_unbalanced_tags():
    assert score_output("html", "<ul><li>Apple</li></ul>")["passed"] is True
    assert score_output("html", "<ul><li>Apple</ul>")["passed"] is False


def test_css_validator_rejects_malformed_rules():
    assert score_output("css", ".panel { padding: 16px; border: 1px solid #ccc; }")["passed"] is True
    assert score_output("css", ".panel { padding 16px; }")["passed"] is False
    assert score_output("css", ".panel { padding: 16px;")["passed"] is False
