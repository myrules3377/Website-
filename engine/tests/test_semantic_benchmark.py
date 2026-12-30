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
