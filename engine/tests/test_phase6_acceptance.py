"""Unit tests for Phase 6 acceptance report helpers (no model inference)."""
import json

import pytest

from own_model import phase6_acceptance as acceptance
from own_model.phase6_acceptance import inject_add_defect, parse_json_object, substantive_lines, validate_long_code_contract_surface, validate_long_code_structure, validate_python_source


def test_parse_json_object_accepts_plain_json_and_fenced_json():
    assert parse_json_object('{"ok": true}') == {"ok": True}
    assert parse_json_object('```json\n{"ok": true}\n```') == {"ok": True}


def test_parse_json_object_rejects_non_object_and_invalid_json():
    with pytest.raises(ValueError):
        parse_json_object("[1, 2]")
    with pytest.raises(ValueError):
        parse_json_object("not json")


def test_substantive_lines_excludes_blank_comment_and_delimiter_only_lines():
    source = "def add(a, b):\n    # comment\n    return a + b\n\n    }\n"
    assert substantive_lines(source) == ["def add(a, b):", "return a + b"]


def test_substantive_lines_rejects_noop_and_constant_filler():
    source = (
        "def a():\n    pass\n"
        "def b():\n    ...\n"
        "def c():\n    return None\n"
        "placeholder_1 = 1\n"
        "def useful(value):\n    return value + 1\n"
    )
    assert substantive_lines(source) == [
        "def a():", "def b():", "def c():", "def useful(value):", "return value + 1"
    ]


def test_line_signature_detects_renamed_repeated_filler():
    signatures = {
        acceptance._line_signature("return alpha + beta"),
        acceptance._line_signature("return left + right"),
    }
    assert len(signatures) == 1


def test_python_syntax_validation_reports_invalid_source():
    assert validate_python_source("def add(a, b):\n    return a + b\n", "ok.py") == []
    errors = validate_python_source("def add(:\n    pass\n", "bad.py")
    assert len(errors) == 1
    assert "Python syntax error" in errors[0]


def test_long_code_structure_requires_distinct_implemented_top_level_declarations():
    source = "\n".join(
        f"def helper_{index}(value): return value + {index + 1}"
        for index in range(32)
    )
    report = validate_long_code_structure(source)
    assert report["status"] == "passed", report["errors"]
    assert report["top_level_declaration_count"] == 32
    assert report["function_count"] == 32


def test_long_code_structure_rejects_too_few_or_duplicate_declarations():
    short = "\n".join(
        f"def helper_{index}(value): return value + {index}"
        for index in range(31)
    )
    assert validate_long_code_structure(short)["status"] == "failed"

    repeated = "\n".join(
        f"def helper_{index}(value): return value + {index}"
        for index in range(31)
    ) + "\ndef helper_0(value): return value + 100"
    report = validate_long_code_structure(repeated)
    assert report["status"] == "failed"
    assert report["duplicate_names"] == ["helper_0"]


def test_long_code_structure_rejects_nested_noop_methods():
    declarations = [
        f"class Helper_{index}:\n    def run(self): pass"
        for index in range(32)
    ]
    report = validate_long_code_structure("\n".join(declarations))
    assert report["status"] == "failed"
    assert len(report["trivial_declarations"]) == 32
    assert all(item["kind"] == "FunctionDef" for item in report["trivial_declarations"])


def test_long_code_structure_rejects_noop_declarations():
    source = "\n".join(f"def helper_{index}(): pass" for index in range(32))
    report = validate_long_code_structure(source)
    assert report["status"] == "failed"
    assert len(report["trivial_declarations"]) == 32


def test_long_code_contract_surface_requires_all_public_functions_once():
    names = (
        "normalize_whitespace", "slugify", "chunk_text", "safe_divide",
        "deep_merge_dicts", "parse_key_value_lines", "is_palindrome", "unique_preserve_order",
    )
    valid = "\n".join(f"def {name}(*args): return None" for name in names)
    assert validate_long_code_contract_surface(valid) == []


def test_long_code_contract_surface_rejects_missing_and_duplicate_functions():
    source = "def slugify(value): return value\ndef slugify(value): return value\n"
    errors = validate_long_code_contract_surface(source)
    assert any("normalize_whitespace" in error and "missing" in error for error in errors)
    assert any("slugify" in error and "defined 2 times" in error for error in errors)


def test_multi_file_requires_initial_generation_execution_before_repair(monkeypatch):
    files = {
        "calculator.py": "def add(a, b):\n    return a + b\n\ndef subtract(a, b):\n    return a - b\n",
        "test_calculator.py": "import unittest\nfrom calculator import add, subtract\nclass CalculatorTests(unittest.TestCase):\n    def test_add(self): self.assertEqual(add(2, 3), 5)\n    def test_subtract(self): self.assertEqual(subtract(2, 3), -1)\n",
    }
    events = []
    completions = iter((
        {"text": json.dumps({"files": [{"path": name, "content": value} for name, value in files.items()]})},
        {"text": json.dumps({"files": [{"path": name, "content": value} for name, value in files.items()]})},
    ))

    def fake_completion(model, tokenizer, prompt, tokens=512):
        events.append("generation" if not events else "repair")
        return next(completions)

    sandbox_results = iter((
        {"status": "passed", "return_code": 0},
        {"status": "failed", "return_code": 1, "stdout": "FAILED (failures=1)"},
        {"status": "passed", "return_code": 0},
    ))
    sandbox_call = 0

    def fake_sandbox(project):
        nonlocal sandbox_call
        labels = ("initial-sandbox", "broken-sandbox", "repair-sandbox")
        events.append(labels[sandbox_call])
        sandbox_call += 1
        return next(sandbox_results)

    monkeypatch.setattr(acceptance, "completion", fake_completion)
    monkeypatch.setattr(acceptance, "execute_python_tests_sandbox", fake_sandbox)
    report = acceptance.multi_file_test(object(), object())

    assert report["status"] == "passed"
    assert events == ["generation", "initial-sandbox", "broken-sandbox", "repair", "repair-sandbox"]
    assert report["generation_execution_validation"]["status"] == "passed"
    assert report["injected_defect_validation"]["status"] == "failed"


def test_inject_add_defect_uses_ast_and_preserves_valid_python():
    source = "def add(a, b):\n    return (a + b)\n"
    broken = inject_add_defect(source)
    assert "return a - b" in broken
    assert validate_python_source(broken, "calculator.py") == []


def test_inject_add_defect_rejects_missing_or_incompatible_add_function():
    with pytest.raises(ValueError):
        inject_add_defect("def subtract(a, b):\n    return a - b\n")
    with pytest.raises(ValueError):
        inject_add_defect("def add(left, right):\n    return left + right\n")


def test_inject_add_defect_changes_all_return_branches():
    source = (
        "def add(a, b):\n"
        "    if a > 0:\n"
        "        return a + b\n"
        "    return b + a\n"
    )
    broken = inject_add_defect(source)
    assert broken.count("return a - b") == 2
    assert validate_python_source(broken, "calculator.py") == []
