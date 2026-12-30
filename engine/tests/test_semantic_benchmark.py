from own_model.semantic_benchmark import execute_python, score_task


def test_python_semantic_runner_checks_real_outputs():
    cases = [
        {"input": [-5, 0, 10]}, {"input": [5, 0, 10]}, {"input": [15, 0, 10]},
    ]
    source = "def clamp(value, low, high):\n    return max(low, min(high, value))\n"
    assert execute_python(source, "clamp", cases) == [0, 5, 10]


def test_python_semantic_runner_rejects_wrong_logic():
    cases = [{"input": [-5, 0, 10]}, {"input": [15, 0, 10]}]
    source = "def clamp(value, low, high):\n    return value\n"
    task = {"language": "python", "function": "clamp", "cases": cases,
            "expected": [0, 10]}
    assert score_task(task, source)["passed"] is False


def test_python_semantic_runner_blocks_imports_and_unsafe_calls():
    cases = [{"input": [1]}]
    unsafe = "import os\ndef answer(value):\n    return value\n"
    try:
        execute_python(unsafe, "answer", cases)
    except (ValueError, SyntaxError):
        pass
    else:
        raise AssertionError("Imports must be rejected by the restricted evaluator.")


def test_python_semantic_runner_rejects_unbounded_loops():
    cases = [{"input": [1]}]
    unsafe = "def answer(value):\n    while True:\n        pass\n"
    try:
        execute_python(unsafe, "answer", cases)
    except ValueError:
        pass
    else:
        raise AssertionError("Loops must be rejected by the restricted evaluator.")

def test_javascript_semantic_runner_checks_actual_return_values():
    import shutil
    import pytest
    from own_model.semantic_benchmark import execute_javascript
    if not shutil.which("node"):
        pytest.skip("Node.js is not installed")
    source = 'function formatGreeting(name) { return "Hi " + name; }'
    cases = [{"input": ["Sam"]}, {"input": ["Ayesha"]}, {"input": [""]}]
    assert execute_javascript(source, "formatGreeting", cases) == ["Hi Sam", "Hi Ayesha", "Hi "]

def test_javascript_semantic_runner_rejects_incorrect_output():
    import shutil
    import pytest
    from own_model.semantic_benchmark import score_task
    if not shutil.which("node"):
        pytest.skip("Node.js is not installed")
    task = {"language": "javascript", "function": "formatGreeting",
            "cases": [{"input": ["Sam"]}], "expected": ["Hello Sam"]}
    assert score_task(task, 'function formatGreeting(name) { return "Hi " + name; }')["passed"] is False

def test_html_and_css_semantic_checks_require_expected_content():
    html = {"language": "html", "expected": [True],
            "expected_contains": ["<li>Apple</li>", "<li>Mango</li>"]}
    assert score_task(html, "<ul><li>Apple</li><li>Mango</li></ul>")["passed"] is True
    assert score_task(html, "<ul><li>Apple</li><li>Orange</li></ul>")["passed"] is False
    css = {"language": "css", "expected": [True],
           "expected_contains": ["padding: 16px", "border: 1px solid"]}
    assert score_task(css, ".panel { padding: 16px; border: 1px solid #ccc; }")["passed"] is True
    assert score_task(css, ".panel { padding: 8px; border: 1px solid #ccc; }")["passed"] is False
