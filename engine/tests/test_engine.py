from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.main import app, safe_path

client = TestClient(app)


def test_health_is_available():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_workspace_file_round_trip(tmp_path, monkeypatch):
    import app.main as main
    monkeypatch.setattr(main, "WORKSPACE", tmp_path.resolve())
    write = client.put("/files", json={"path": "src/hello.py", "content": "print('hello')"})
    assert write.status_code == 200
    read = client.get("/files", params={"path": "src/hello.py"})
    assert read.status_code == 200
    assert read.json()["content"] == "print('hello')"


def test_path_traversal_is_rejected(tmp_path, monkeypatch):
    import app.main as main
    monkeypatch.setattr(main, "WORKSPACE", tmp_path.resolve())
    with pytest.raises(Exception):
        safe_path("../outside.txt")
    response = client.put("/files", json={"path": "../outside.txt", "content": "no"})
    assert response.status_code == 400


def test_generated_project_validates_files_and_does_not_save(monkeypatch, tmp_path):
    import app.main as main
    monkeypatch.setattr(main, "WORKSPACE", tmp_path.resolve())

    async def fake_model(messages, timeout=240):
        return '{"project_name":"Demo","summary":"A small web app","files":[{"path":"index.html","content":"<h1>Hello</h1>"},{"path":"src/app.js","content":"console.log(1)"}]}'

    monkeypatch.setattr(main, "call_local_model", fake_model)
    response = client.post("/generate-project", json={
        "prompt": "Build a small web app with a landing page and interactive button.",
        "project_name": "Demo",
        "target": "web"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["file_count"] == 2
    assert data["saved"] is False
    assert [item["path"] for item in data["files"]] == ["index.html", "src/app.js"]
    assert not (tmp_path / "index.html").exists()


def test_generated_project_rejects_unsafe_paths(monkeypatch):
    import app.main as main

    async def fake_model(messages, timeout=240):
        return '{"project_name":"Bad","files":[{"path":"../outside.py","content":"no"}]}'

    monkeypatch.setattr(main, "call_local_model", fake_model)
    response = client.post("/generate-project", json={"prompt": "Build a python utility app."})
    assert response.status_code == 502


def test_project_name_is_sanitized(tmp_path, monkeypatch):
    import app.main as main
    monkeypatch.setattr(main, "WORKSPACE", tmp_path.resolve())
    response = client.post("/projects", params={"name": "My Demo!"})
    assert response.status_code == 200
    assert (tmp_path / "My Demo").is_dir()
