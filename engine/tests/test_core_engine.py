from app.core_engine import generate_starter, list_languages


def test_registry_contains_twelve_languages():
    languages = list_languages()
    assert len(languages) == 12
    assert {item["id"] for item in languages} >= {
        "python", "javascript", "typescript", "html", "css", "java",
        "kotlin", "c", "cpp", "dart", "sql", "php"
    }


def test_generate_python_starter():
    result = generate_starter("python", "Study Planner", "Make a simple planner")
    assert result["path"] == "main.py"
    assert "Study Planner" in result["content"]
    assert "def main" in result["content"]
    assert result["engine"] == "offline-template-v1"


def test_generate_language_is_case_insensitive():
    result = generate_starter("KOTLIN", "Demo", "Offline app")
    assert result["path"] == "main.kt"
    assert "fun main()" in result["content"]


def test_unsupported_language_is_rejected():
    import pytest
    with pytest.raises(ValueError):
        generate_starter("brainfuck", "Demo", "test")
