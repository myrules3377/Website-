import pytest
from fastapi.testclient import TestClient
from app.main import OwnModelGenerateRequest, app, safe_path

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


def test_project_create_save_and_load_round_trip(tmp_path, monkeypatch):
    import app.main as main
    monkeypatch.setattr(main, "WORKSPACE", tmp_path.resolve())
    created = client.post("/projects", json={"name": "Study Planner"})
    assert created.status_code == 200
    payload = {"files": [
        {"path": "index.html", "content": "<h1>Planner</h1>"},
        {"path": "src/app.js", "content": "console.log('ready')"}
    ]}
    saved = client.put("/projects/Study%20Planner/files", json=payload)
    assert saved.status_code == 200
    assert saved.json()["file_count"] == 2
    loaded = client.get("/projects/Study%20Planner/files")
    assert loaded.status_code == 200
    assert {item["path"]: item["content"] for item in loaded.json()["files"]} == {
        "index.html": "<h1>Planner</h1>",
        "src/app.js": "console.log('ready')"
    }
    projects = client.get("/projects").json()["projects"]
    assert any(item["name"] == "Study Planner" and item["file_count"] == 2 for item in projects)


def test_project_save_rejects_duplicate_and_unsafe_paths(tmp_path, monkeypatch):
    import app.main as main
    monkeypatch.setattr(main, "WORKSPACE", tmp_path.resolve())
    duplicate = client.put("/projects/Demo/files", json={"files": [
        {"path": "index.html", "content": "one"},
        {"path": "index.html", "content": "two"}
    ]})
    assert duplicate.status_code == 400
    unsafe = client.put("/projects/Demo/files", json={"files": [
        {"path": "../outside.txt", "content": "no"}
    ]})
    assert unsafe.status_code == 422
    assert not (tmp_path.parent / "outside.txt").exists()


def test_project_save_enforces_total_size(tmp_path, monkeypatch):
    import app.main as main
    monkeypatch.setattr(main, "WORKSPACE", tmp_path.resolve())
    monkeypatch.setattr(main, "MAX_PROJECT_BYTES", 8)
    response = client.put("/projects/Demo/files", json={"files": [
        {"path": "a.txt", "content": "12345"},
        {"path": "b.txt", "content": "67890"}
    ]})
    assert response.status_code == 413


def test_generated_project_validates_files_and_does_not_save(monkeypatch, tmp_path):
    import app.main as main
    monkeypatch.setattr(main, "WORKSPACE", tmp_path.resolve())

    async def fake_model(messages, timeout=240):
        return """```json
{"project_name":"Demo","summary":"A small web app","files":[{"path":"index.html","content":"<h1>Hello</h1>"},{"path":"src/app.js","content":"console.log(1)"}]}
```"""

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


def test_modify_mode_passes_existing_project_context(monkeypatch):
    import app.main as main
    captured = {}

    async def fake_model(messages, timeout=240):
        captured["messages"] = messages
        return '{"project_name":"Demo","summary":"Updated UI","files":[{"path":"index.html","content":"<h1>Updated</h1>"}]}'

    monkeypatch.setattr(main, "call_local_model", fake_model)
    response = client.post("/generate-project", json={
        "prompt": "Add a responsive navigation bar and keep the existing content.",
        "project_name": "Demo",
        "target": "web",
        "mode": "modify",
        "existing_files": [{"path": "index.html", "content": "<h1>Old</h1>"}]
    })
    assert response.status_code == 200
    assert "Modify the existing project" in captured["messages"][0]["content"]
    assert "Old" in captured["messages"][1]["content"]


def test_modify_mode_requires_existing_files():
    response = client.post("/generate-project", json={
        "prompt": "Improve this project and add a settings page.",
        "mode": "modify"
    })
    assert response.status_code == 400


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
    response = client.post("/projects", json={"name": "My Demo!"})
    assert response.status_code == 200
    assert (tmp_path / "My Demo").is_dir()


def test_assist_returns_local_project_review(monkeypatch):
    import app.main as main
    captured = {}

    async def fake_model(messages, timeout=240):
        captured["messages"] = messages
        return "The app uses a simple HTML entry point. Consider adding input validation."

    monkeypatch.setattr(main, "call_local_model", fake_model)
    response = client.post("/assist", json={
        "action": "analyze",
        "prompt": "Review this project for reliability.",
        "files": [{"path": "index.html", "content": "<h1>Hello</h1>"}]
    })
    assert response.status_code == 200
    assert response.json()["action"] == "analyze"
    assert "input validation" in response.json()["answer"]
    assert "Review architecture" in captured["messages"][0]["content"]


def test_project_zip_export_contains_saved_files(tmp_path, monkeypatch):
    import io
    import zipfile
    import app.main as main
    monkeypatch.setattr(main, "WORKSPACE", tmp_path.resolve())
    client.put("/projects/ExportDemo/files", json={"files": [
        {"path": "index.html", "content": "<h1>Export</h1>"},
        {"path": "src/app.js", "content": "console.log('zip')"}
    ]})
    response = client.get("/projects/ExportDemo/export")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/zip")
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        assert set(archive.namelist()) == {"index.html", "src/app.js"}
        assert archive.read("index.html").decode() == "<h1>Export</h1>"


def test_project_context_persists_and_reloads(tmp_path, monkeypatch):
    import app.main as main
    monkeypatch.setattr(main, "WORKSPACE", tmp_path.resolve())
    client.post("/projects", json={"name": "Context Demo"})
    saved = client.put("/projects/Context%20Demo/context", json={"content": "Use Kotlin and Compose. Keep functions small."})
    assert saved.status_code == 200
    loaded = client.get("/projects/Context%20Demo/context")
    assert loaded.status_code == 200
    assert "Kotlin and Compose" in loaded.json()["content"]


def test_requirement_questions_zero_limit_skips_model(monkeypatch):
    import app.main as main

    async def should_not_call_model(messages, timeout=240):
        raise AssertionError("Model must not be called for a zero question limit.")

    monkeypatch.setattr(main, "call_local_model", should_not_call_model)
    response = client.post("/requirements/questions", json={
        "prompt": "Build a simple offline video player.",
        "target": "android",
        "question_limit": 0
    })
    assert response.status_code == 200
    assert response.json() == {"questions": [], "question_limit": 0}


def test_requirement_questions_respect_requested_limit(monkeypatch):
    import app.main as main
    captured = {}

    async def fake_model(messages, timeout=240):
        captured["system"] = messages[0]["content"]
        return '{"questions":[{"question":"Which platform?"},{"question":"Which theme?"},{"question":"Need offline support?"}]}'

    monkeypatch.setattr(main, "call_local_model", fake_model)
    response = client.post("/requirements/questions", json={
        "prompt": "Build a personal study planner app.",
        "target": "web",
        "question_limit": 2
    })
    assert response.status_code == 200
    assert len(response.json()["questions"]) == 2
    assert "no more than 2 questions" in captured["system"]


def test_requirement_question_limit_validation():
    response = client.post("/requirements/questions", json={
        "prompt": "Build a simple web application.",
        "question_limit": 10001
    })
    assert response.status_code == 422



def test_runtime_status_does_not_mistake_generic_server_for_owned_model(monkeypatch, tmp_path):
    import app.main as main

    monkeypatch.setattr(main, "MODEL_HOME", tmp_path / "missing-model")
    response = client.get("/runtime/status")
    assert response.status_code == 200
    data = response.json()
    assert data["engine_ready"] is True
    assert data["owned_model"]["manifest_valid"] is False
    assert data["owned_model"]["weights_present"] is False
    assert data["owned_model"]["ready"] is False
    assert data["generation_ready"] is False


def test_runtime_status_requires_random_initialization_manifest_and_weights(monkeypatch, tmp_path):
    import app.main as main

    model_home = tmp_path / "own-model"
    model_home.mkdir()
    import hashlib
    checkpoint = model_home / "checkpoint.pt"
    checkpoint.write_bytes(b"test-checkpoint")
    digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    manifest = {
        "training_origin": "random_initialization",
        "architecture": "test-transformer",
        "model_config": {"width": 8},
        "tokenizer": {"type": "utf8-byte-v1"},
        "checkpoint": {"file": "checkpoint.pt", "sha256": digest},
    }
    (model_home / "model-manifest.json").write_text(__import__("json").dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(main, "MODEL_HOME", model_home)
    monkeypatch.setattr(main, "get_cached_owned_model", lambda: (object(), object(), manifest))
    response = client.get("/runtime/status")
    assert response.status_code == 200
    data = response.json()
    assert data["owned_model"]["manifest_valid"] is True
    assert data["owned_model"]["weights_present"] is True
    assert data["owned_model"]["checkpoint_verified"] is True
    assert data["owned_model"]["inference_load_verified"] is True
    assert data["owned_model"]["ready"] is True
    assert data["generation_ready"] is True


def test_runtime_status_rejects_checkpoint_hash_mismatch(monkeypatch, tmp_path):
    import json
    import app.main as main

    model_home = tmp_path / "own-model"
    model_home.mkdir()
    (model_home / "checkpoint.pt").write_bytes(b"tampered")
    manifest = {
        "training_origin": "random_initialization",
        "architecture": "test-transformer",
        "model_config": {"width": 8},
        "tokenizer": {"type": "utf8-byte-v1"},
        "checkpoint": {"file": "checkpoint.pt", "sha256": "0" * 64},
    }
    (model_home / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(main, "MODEL_HOME", model_home)
    data = client.get("/runtime/status").json()
    assert data["owned_model"]["manifest_valid"] is True
    assert data["owned_model"]["weights_present"] is True
    assert data["owned_model"]["checkpoint_verified"] is False
    assert data["owned_model"]["ready"] is False


def test_owned_model_generate_uses_verified_inference_module(monkeypatch, tmp_path):
    import sys
    import types
    import app.main as main

    calls = {}
    fake_module = types.ModuleType("own_model.inference")

    def fake_load(model_home, device="cpu"):
        calls["model_home"] = model_home
        calls["device"] = device
        return object(), object(), {
            "model_name": "Test scratch model",
            "architecture": "test-transformer",
            "training": {"steps": 12},
            "warning": "Smoke model only",
        }

    def fake_generate(model, tokenizer, prompt, **kwargs):
        calls["prompt"] = prompt
        calls["kwargs"] = kwargs
        return prompt + " generated"

    fake_module.load_owned_model = fake_load
    fake_module.generate_text = fake_generate
    fake_module.generate_deliberate_answer = lambda model, tokenizer, prompt, **kwargs: {
        "output": prompt + " reviewed", "reasoning_passes": 2, "draft_kept_private": True
    }
    monkeypatch.setitem(sys.modules, "own_model.inference", fake_module)
    monkeypatch.setattr(main, "MODEL_HOME", tmp_path / "model")
    response = client.post("/own-model/generate", json={
        "prompt": "Roman Urdu: Python function banao",
        "max_new_tokens": 16,
        "temperature": 0.7,
        "top_k": 20,
        "reasoning_mode": "fast",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["model_name"] == "Test scratch model"
    assert data["training_steps"] == 12
    assert data["output"].endswith(" generated")
    assert calls["device"] == "cpu"
    assert data["reasoning_mode"] == "fast"
    assert data["reasoning_passes"] == 1
    assert calls["kwargs"] == {"max_new_tokens": 16, "temperature": 1.0, "top_k": 1, "do_sample": False}


def test_owned_model_generate_returns_clear_error_without_checkpoint(monkeypatch):
    import sys
    import types
    import app.main as main

    fake_module = types.ModuleType("own_model.inference")

    def missing_model(*args, **kwargs):
        raise FileNotFoundError("manifest missing")

    fake_module.load_owned_model = missing_model
    fake_module.generate_text = lambda *args, **kwargs: "unreachable"
    fake_module.generate_deliberate_answer = lambda *args, **kwargs: {"output": "unreachable", "reasoning_passes": 2}
    monkeypatch.setitem(sys.modules, "own_model.inference", fake_module)
    response = client.post("/own-model/generate", json={"prompt": "hello", "reasoning_mode": "fast"})
    assert response.status_code == 503
    assert "No owned-model checkpoint is installed" in response.json()["detail"]



def test_validate_endpoint_checks_python_json_and_javascript_without_execution():
    response = client.post("/validate", json={"files": [
        {"path": "main.py", "content": "def main():\n    return 1\n"},
        {"path": "settings.json", "content": '{"ok": true}'},
        {"path": "app.js", "content": "const value = 1;"},
    ]})
    assert response.status_code == 200
    data = response.json()
    assert data["execution_performed"] is False
    assert data["failed"] == 0
    assert data["passed"] >= 2


def test_validate_endpoint_reports_invalid_python_and_json():
    response = client.post("/validate", json={"files": [
        {"path": "broken.py", "content": "def bad(:\n  pass"},
        {"path": "broken.json", "content": "{bad json}"},
    ]})
    assert response.status_code == 200
    data = response.json()
    assert data["failed"] == 2
    assert {item["status"] for item in data["checks"]} == {"failed"}


def test_validate_endpoint_skips_unknown_languages():
    response = client.post("/validate", json={"files": [
        {"path": "MainActivity.kt", "content": "fun main() = Unit"}
    ]})
    assert response.status_code == 200
    assert response.json()["skipped"] == 1


def test_owned_model_project_generation_returns_review_only_files(monkeypatch):
    import json
    import sys
    import types

    import app.main as main

    fake = types.ModuleType("own_model.inference")
    fake.load_owned_model = lambda model_home, device="cpu": (
        object(), object(), {
            "model_name": "MY OWN experimental model",
            "checkpoint": {"sha256": "a" * 64},
        }
    )
    fake.generate_text = lambda *args, **kwargs: json.dumps({
        "project_name": "Owned Model Demo",
        "summary": "A tiny generated demo",
        "files": [{"path": "README.md", "content": "# Demo\\nReview this output."},
                  {"path": "src/main.py", "content": "print('hello')"}],
    })
    monkeypatch.setitem(sys.modules, "own_model.inference", fake)
    response = client.post("/own-model/project", json={
        "prompt": "Create a small Python greeting project.",
        "target": "python",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["model_name"] == "MY OWN experimental model"
    assert data["file_count"] == 2
    assert data["saved"] is False
    assert data["executed"] is False
    assert data["checkpoint_sha256"] == "a" * 64
    assert "not been compiled" in data["warning"]


def test_owned_model_project_generation_rejects_unsafe_model_paths(monkeypatch):
    import json
    import sys
    import types

    fake = types.ModuleType("own_model.inference")
    fake.load_owned_model = lambda model_home, device="cpu": (
        object(), object(), {"model_name": "test", "checkpoint": {"sha256": "b" * 64}}
    )
    fake.generate_text = lambda *args, **kwargs: json.dumps({
        "project_name": "Unsafe",
        "files": [{"path": "../escape.py", "content": "no"}],
    })
    monkeypatch.setitem(sys.modules, "own_model.inference", fake)
    response = client.post("/own-model/project", json={"prompt": "Create a safe project.", "target": "python"})
    assert response.status_code == 502
    assert "unsafe segment" in response.json()["detail"]


def test_owned_model_project_modify_requires_existing_files():
    response = client.post("/own-model/project", json={
        "prompt": "Modify the existing project to add a settings screen.",
        "mode": "modify",
        "existing_files": [],
    })
    assert response.status_code == 400


def test_owned_model_modify_preserves_unmentioned_existing_files(monkeypatch):
    import json
    import sys
    import types

    fake = types.ModuleType("own_model.inference")
    fake.load_owned_model = lambda model_home, device="cpu": (
        object(), object(), {"model_name": "test", "checkpoint": {"sha256": "c" * 64}}
    )
    fake.generate_text = lambda *args, **kwargs: json.dumps({
        "project_name": "Demo",
        "files": [{"path": "index.html", "content": "<h1>Updated</h1>"}],
    })
    monkeypatch.setitem(sys.modules, "own_model.inference", fake)
    response = client.post("/own-model/project", json={
        "prompt": "Update the homepage title but keep the helper file.",
        "project_name": "Demo",
        "mode": "modify",
        "existing_files": [
            {"path": "index.html", "content": "<h1>Old</h1>"},
            {"path": "src/helper.js", "content": "export const safe = true;"},
        ],
    })
    assert response.status_code == 200
    files = {item["path"]: item["content"] for item in response.json()["files"]}
    assert files["index.html"] == "<h1>Updated</h1>"
    assert files["src/helper.js"] == "export const safe = true;"


def test_owned_model_runtime_is_cached_per_checkpoint_version(monkeypatch, tmp_path):
    import sys
    import types
    import app.main as main

    monkeypatch.setattr(main, "MODEL_HOME", tmp_path / "missing-model")
    monkeypatch.setattr(main, "_OWN_MODEL_CACHE", {})
    monkeypatch.setattr(main, "OWN_MODEL_QUANTIZE_CPU", False)
    calls = {"load": 0}
    fake = types.ModuleType("own_model.inference")

    def fake_load(model_home, device="cpu"):
        calls["load"] += 1
        return "model", "tokenizer", {"model_name": "cache-test"}

    fake.load_owned_model = fake_load
    monkeypatch.setitem(sys.modules, "own_model.inference", fake)
    first = main.get_cached_owned_model()
    second = main.get_cached_owned_model()
    assert first is second
    assert calls["load"] == 1


def test_owned_model_generate_request_defaults_to_deep_reasoning_and_allows_fast_mode():
    deep = OwnModelGenerateRequest(prompt="Solve this multi-step task.")
    fast = OwnModelGenerateRequest(prompt="Solve this task.", reasoning_mode="fast")
    assert deep.reasoning_mode == "deep"
    assert fast.reasoning_mode == "fast"
    assert deep.max_new_tokens >= 16


def test_owned_model_generate_routes_deep_mode_to_reviewed_response(monkeypatch, tmp_path):
    import sys
    import types
    import app.main as main

    fake_module = types.ModuleType("own_model.inference")
    fake_module.load_owned_model = lambda *args, **kwargs: (
        object(), object(), {"model_name": "Deep test", "architecture": "v3", "training": {"steps": 30}}
    )
    fake_module.generate_text = lambda *args, **kwargs: "wrong route"
    fake_module.generate_deliberate_answer = lambda model, tokenizer, prompt, **kwargs: {
        "output": "Reviewed answer", "reasoning_passes": 2, "draft_kept_private": True
    }
    monkeypatch.setitem(sys.modules, "own_model.inference", fake_module)
    monkeypatch.setattr(main, "MODEL_HOME", tmp_path / "deep-model")
    response = client.post("/own-model/generate", json={
        "prompt": "Solve a multi-step reasoning problem.",
        "reasoning_mode": "deep",
        "max_new_tokens": 64,
    })
    assert response.status_code == 200
    data = response.json()
    assert data["output"] == "Reviewed answer"
    assert data["reasoning_mode"] == "deep"
    assert data["reasoning_passes"] == 2


def test_owned_model_deep_mode_uses_verified_arithmetic_tool_without_checkpoint(monkeypatch, tmp_path):
    import app.main as main

    monkeypatch.setattr(main, "MODEL_HOME", tmp_path / "no-checkpoint")
    monkeypatch.setattr(main, "_OWN_MODEL_CACHE", {})
    prompt = (
        "Question: Stock problem 100001. A shop has 45 notebooks. It receives 22 more. "
        "A stock simulation then multiplies the updated count by 5, and 16 are removed. "
        "What is the simulated final count?"
    )
    response = client.post("/own-model/generate", json={
        "prompt": prompt, "reasoning_mode": "deep", "max_new_tokens": 32,
    })
    assert response.status_code == 200
    data = response.json()
    assert data["tool_verified"] is True
    assert data["tool_category"] == "arithmetic-en"
    assert data["reasoning_passes"] == 0
    assert data["output"].endswith("Final answer: 319")
    assert data["model_name"] == "MY OWN · Verified Local Reasoning Tools"


def test_owned_checkpoint_readiness_does_not_require_external_model_server(tmp_path, monkeypatch):
    import hashlib
    import json
    import app.main as main

    model_home = tmp_path / "models" / "own-model"
    model_home.mkdir(parents=True)
    checkpoint = model_home / "checkpoint.pt"
    checkpoint.write_bytes(b"test-checkpoint-bytes")
    manifest = {
        "training_origin": "random_initialization",
        "architecture": "test-architecture",
        "model_config": {"architecture": "test-architecture"},
        "tokenizer": {"type": "utf8-byte-v1"},
        "checkpoint": {
            "file": "checkpoint.pt",
            "sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        },
    }
    (model_home / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(main, "MODEL_HOME", model_home)
    monkeypatch.setattr(main, "MODEL_URL", "http://127.0.0.1:1/v1")
    monkeypatch.setattr(main, "get_cached_owned_model", lambda: (object(), object(), manifest))

    status = client.get("/runtime/status")
    assert status.status_code == 200
    data = status.json()
    assert data["compatible_model_server_connected"] is False
    assert data["owned_model"]["checkpoint_verified"] is True
    assert data["generation_ready"] is True

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["model_ready"] is True
    assert health.json()["generation_ready"] is True



def test_runtime_status_rejects_hash_valid_but_unloadable_checkpoint(tmp_path, monkeypatch):
    import hashlib
    import json
    import app.main as main

    model_home = tmp_path / "models" / "own-model"
    model_home.mkdir(parents=True)
    checkpoint = model_home / "checkpoint.pt"
    checkpoint.write_bytes(b"not-a-valid-torch-checkpoint")
    manifest = {
        "training_origin": "random_initialization",
        "architecture": "test-architecture",
        "model_config": {"architecture": "test-architecture"},
        "tokenizer": {"type": "utf8-byte-v1"},
        "checkpoint": {
            "file": "checkpoint.pt",
            "sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        },
    }
    (model_home / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(main, "MODEL_HOME", model_home)
    monkeypatch.setattr(main, "MODEL_URL", "http://127.0.0.1:1/v1")

    def fail_loading():
        raise ValueError("checkpoint weights cannot be loaded")

    monkeypatch.setattr(main, "get_cached_owned_model", fail_loading)
    status = client.get("/runtime/status")
    assert status.status_code == 200
    data = status.json()
    assert data["owned_model"]["checkpoint_verified"] is True
    assert data["owned_model"]["inference_load_verified"] is False
    assert data["owned_model"]["ready"] is False
    assert data["generation_ready"] is False


def test_model_import_extracts_nested_zip_and_verifies_native_checkpoint(tmp_path, monkeypatch):
    import hashlib
    import io
    import json
    import sys
    import types
    import zipfile
    import app.main as main

    model_home = tmp_path / "models" / "own-model"
    monkeypatch.setattr(main, "MODEL_HOME", model_home)
    monkeypatch.setattr(main, "_OWN_MODEL_CACHE", {})

    manifest = {
        "training_origin": "random_initialization",
        "model_name": "Nested ZIP test model",
        "architecture": "test-architecture",
        "model_config": {},
        "tokenizer": {},
        "checkpoint": {"file": "weights.pt", "sha256": hashlib.sha256(b"test-weights").hexdigest()},
    }
    nested = io.BytesIO()
    with zipfile.ZipFile(nested, "w") as archive:
        archive.writestr("model/model-manifest.json", json.dumps(manifest))
        archive.writestr("model/weights.pt", b"test-weights")

    outer = io.BytesIO()
    with zipfile.ZipFile(outer, "w") as archive:
        archive.writestr("downloaded/model-files.zip", nested.getvalue())

    fake_module = types.ModuleType("own_model.inference")
    def fake_load_owned_model(directory, device="cpu"):
        assert (directory / "model-manifest.json").is_file()
        assert (directory / "weights.pt").read_bytes() == b"test-weights"
        return object(), object(), manifest
    fake_module.load_owned_model = fake_load_owned_model
    monkeypatch.setitem(sys.modules, "own_model.inference", fake_module)

    response = client.post(
        "/own-model/install",
        content=outer.getvalue(),
        headers={"Content-Type": "application/zip"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["installed"] is True
    assert response.json()["ready"] is True
    assert response.json()["files_processed"] == 2
    assert (model_home / "model-manifest.json").is_file()
    assert (model_home / "weights.pt").read_bytes() == b"test-weights"


def test_model_import_rejects_zip_path_traversal(tmp_path, monkeypatch):
    import io
    import zipfile
    import app.main as main

    monkeypatch.setattr(main, "MODEL_HOME", tmp_path / "models" / "own-model")
    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w") as archive:
        archive.writestr("../outside.txt", "not allowed")
    response = client.post(
        "/own-model/install",
        content=archive_bytes.getvalue(),
        headers={"Content-Type": "application/zip"},
    )
    assert response.status_code == 422
    assert "unsafe path" in response.json()["detail"].lower()


def test_model_import_enforces_thirty_extracted_file_limit(tmp_path, monkeypatch):
    import io
    import zipfile
    import app.main as main

    monkeypatch.setattr(main, "MODEL_HOME", tmp_path / "models" / "own-model")
    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w") as archive:
        for index in range(31):
            archive.writestr(f"weights/part-{index}.bin", b"x")
    response = client.post(
        "/own-model/install",
        content=archive_bytes.getvalue(),
        headers={"Content-Type": "application/zip"},
    )
    assert response.status_code == 422
    assert "30 model files" in response.json()["detail"].lower()
