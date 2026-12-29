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
