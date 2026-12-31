"""Unit tests for Phase 6 acceptance report helpers (no model inference)."""
import pytest

from own_model.phase6_acceptance import inject_add_defect, parse_json_object, substantive_lines, validate_python_source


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


def test_python_syntax_validation_reports_invalid_source():
    assert validate_python_source("def add(a, b):\n    return a + b\n", "ok.py") == []
    errors = validate_python_source("def add(:\n    pass\n", "bad.py")
    assert len(errors) == 1
    assert "Python syntax error" in errors[0]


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
