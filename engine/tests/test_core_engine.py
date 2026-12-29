from app.core_engine import generate_project, generate_starter, list_languages


def test_registry_contains_twelve_languages():
    languages = list_languages()
    assert len(languages) == 12
    assert {item["id"] for item in languages} == {
        "python", "javascript", "typescript", "html", "css", "java",
        "kotlin", "c", "cpp", "dart", "sql", "php"
    }


def test_generate_python_starter():
    result = generate_starter("python", "Study Planner", "Make a simple planner")
    assert result["path"] == "main.py"
    assert "Study Planner" in result["content"]
    assert "def main" in result["content"]
    assert result["engine"] == "offline-template-v2"


def test_generate_language_is_case_insensitive():
    result = generate_starter("KOTLIN", "Demo", "Offline app")
    assert result["path"] == "main.kt"
    assert "fun main()" in result["content"]


def test_unsupported_language_is_rejected():
    import pytest
    with pytest.raises(ValueError):
        generate_starter("brainfuck", "Demo", "test")


def test_web_project_has_multiple_files():
    result = generate_project("web", "Study Site", "Learning website")
    paths = {item["path"] for item in result["files"]}
    assert paths == {"index.html", "style.css", "app.js", "README.md"}
    assert result["file_count"] == 4


def test_python_project_is_runnable_starter():
    result = generate_project("python", "Study Tool", "Study helper")
    files = {item["path"]: item["content"] for item in result["files"]}
    assert "main.py" in files and "README.md" in files
    assert 'if __name__ == "__main__"' in files["main.py"]


def test_android_project_has_gradle_and_compose_files():
    result = generate_project("android", "Demo App", "Demo")
    paths = {item["path"] for item in result["files"]}
    assert "settings.gradle.kts" in paths
    assert "app/build.gradle.kts" in paths
    assert any(path.endswith("MainActivity.kt") for path in paths)


def test_unknown_target_rejected():
    import pytest
    with pytest.raises(ValueError):
        generate_project("unknown", "Demo", "test")



def test_fullstack_target_contains_frontend_and_api_backend():
    result = generate_project("fullstack", "Portal", "A portal with an API")
    paths = {item["path"] for item in result["files"]}
    assert {"frontend/index.html", "frontend/app.js", "backend/main.py", "backend/requirements.txt", "README.md"} <= paths


def test_desktop_target_is_a_tkinter_gui_scaffold():
    result = generate_project("desktop", "Desktop Tool", "A small desktop tool")
    files = {item["path"]: item["content"] for item in result["files"]}
    assert "main.py" in files
    assert "tkinter" in files["main.py"]
    assert "mainloop()" in files["main.py"]
