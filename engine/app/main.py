import json
import os
import re
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

WORKSPACE = Path(os.getenv("WORKSPACE_ROOT", "./workspace")).resolve()
MODEL_URL = os.getenv("LOCAL_MODEL_URL", "http://127.0.0.1:8080/v1").rstrip("/")
MODEL_NAME = os.getenv("LOCAL_MODEL_NAME", "local-coder")
MAX_PROJECT_FILES = 40
MAX_PROJECT_BYTES = 2_000_000

app = FastAPI(title="MY OWN AI CODE STUDIO Local Engine", version="0.2.0")
allowed = os.getenv("STUDIO_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in allowed.split(",") if x.strip()],
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Content-Type"],
)


class FileWrite(BaseModel):
    path: str = Field(min_length=1, max_length=240)
    content: str = Field(max_length=1_000_000)


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    language: str = Field(default="text", max_length=40)
    current_file: str = Field(default="untitled", max_length=240)
    current_code: str = Field(default="", max_length=100_000)


class ProjectGenerateRequest(BaseModel):
    prompt: str = Field(min_length=8, max_length=12000)
    project_name: str = Field(default="Generated Project", min_length=1, max_length=80)
    target: Literal["web", "python", "android", "fullstack", "desktop"] = "web"
    existing_files: list[dict[str, str]] = Field(default_factory=list, max_length=20)


class GeneratedFile(BaseModel):
    path: str = Field(min_length=1, max_length=240)
    content: str = Field(max_length=250_000)

    @field_validator("path")
    @classmethod
    def validate_relative_path(cls, value: str) -> str:
        normalized = value.replace("\\", "/").strip()
        parts = normalized.split("/")
        if normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
            raise ValueError("Generated paths must be relative.")
        if any(part in ("", ".", "..") for part in parts):
            raise ValueError("Generated path contains an unsafe segment.")
        if any(ord(char) < 32 for char in normalized):
            raise ValueError("Generated path contains control characters.")
        return normalized


def safe_path(relative: str) -> Path:
    normalized = relative.replace("\\", "/").strip()
    parts = normalized.split("/")
    if not normalized or normalized.startswith("/") or re.match(r"^[A-Za-z]:", normalized):
        raise HTTPException(status_code=400, detail="Path must be relative to the workspace.")
    if any(part in ("", ".", "..") for part in parts):
        raise HTTPException(status_code=400, detail="Path contains an unsafe segment.")
    candidate = (WORKSPACE / normalized).resolve()
    if candidate != WORKSPACE and WORKSPACE not in candidate.parents:
        raise HTTPException(status_code=400, detail="Path is outside the workspace.")
    return candidate


def extract_json_object(raw: str) -> dict:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^\`\`\`(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*\`\`\`$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("Model output did not contain a JSON object.")
    result = json.loads(text[start : end + 1])
    if not isinstance(result, dict):
        raise ValueError("Project response must be a JSON object.")
    return result


async def call_local_model(messages: list[dict], timeout: float = 240) -> str:
    payload = {"model": MODEL_NAME, "temperature": 0.2, "messages": messages}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(f"{MODEL_URL}/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ValueError("Empty model output")
            return content.strip()
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Local model is unavailable or returned an invalid response. Start a compatible local model server and retry.",
        ) from exc


@app.get("/health")
async def health():
    ready = False
    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            response = await client.get(f"{MODEL_URL}/models")
            ready = response.is_success
    except httpx.HTTPError:
        pass
    return {"status": "ok", "model_ready": ready, "model_endpoint": "loopback-local"}


@app.get("/projects")
async def list_projects():
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    projects = []
    for item in sorted(WORKSPACE.iterdir(), key=lambda path: path.name.lower()):
        if item.is_dir() and not item.is_symlink():
            projects.append({"name": item.name, "path": item.name})
    return {"projects": projects}


@app.post("/projects")
async def create_project(name: str):
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "", name).strip(" .")
    if not cleaned or cleaned in (".", "..") or len(cleaned) > 80:
        raise HTTPException(status_code=400, detail="Choose a valid project name.")
    target = safe_path(cleaned)
    target.mkdir(parents=True, exist_ok=True)
    return {"created": True, "name": cleaned, "path": cleaned}


@app.put("/files")
async def write_file(request: FileWrite):
    target = safe_path(request.path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(request.content, encoding="utf-8")
    return {"saved": True, "path": request.path, "bytes": len(request.content.encode("utf-8"))}


@app.get("/files")
async def read_file(path: str):
    target = safe_path(path)
    if not target.is_file():
        raise HTTPException(status_code=404, detail="File not found.")
    return {"path": path, "content": target.read_text(encoding="utf-8")}


@app.post("/generate")
async def generate(request: GenerateRequest):
    content = await call_local_model(
        [
            {
                "role": "system",
                "content": "You are a careful coding assistant. Return only the complete replacement source code for the requested file. Do not claim to run or test code. Do not include markdown fences.",
            },
            {
                "role": "user",
                "content": f"File: {request.current_file}\nLanguage: {request.language}\nInstruction: {request.prompt}\nCurrent source:\n{request.current_code}",
            },
        ]
    )
    return {"code": content}


@app.post("/generate-project")
async def generate_project(request: ProjectGenerateRequest):
    target_guidance = {
        "web": "Create a responsive browser application using HTML, CSS and vanilla JavaScript unless the request explicitly needs another framework.",
        "python": "Create a runnable Python application with clear modules and a README.",
        "android": "Create an Android project using Kotlin and Jetpack Compose, including Gradle configuration and source files.",
        "fullstack": "Create a coherent frontend and backend application with clear API boundaries and setup documentation.",
        "desktop": "Create a desktop application with a practical, documented project structure.",
    }[request.target]
    existing = request.existing_files[:20]
    raw = await call_local_model(
        [
            {
                "role": "system",
                "content": (
                    "You are a senior software architect and coding agent. Generate a coherent multi-file starter project. "
                    'Return ONLY valid JSON, no markdown fences, using this exact shape: {"project_name":"short name","summary":"what was created","files":[{"path":"relative/path.ext","content":"complete file text"}]}. '
                    "Include all essential files and a README with setup/run instructions. Do not claim tests were run. "
                    "Never include secrets, credentials, destructive scripts, or binary data. "
                    f"Generate at most {MAX_PROJECT_FILES} files and keep total source under {MAX_PROJECT_BYTES} bytes. "
                    "Use relative safe file paths only; do not use absolute paths or .. segments."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Project name: {request.project_name}\nTarget: {request.target}\n"
                    f"Target guidance: {target_guidance}\nUser requirements: {request.prompt}\n"
                    f"Existing project context (do not silently remove existing files): {json.dumps(existing, ensure_ascii=False)}"
                ),
            },
        ]
    )
    try:
        result = extract_json_object(raw)
        files_raw = result.get("files")
        if not isinstance(files_raw, list) or not files_raw:
            raise ValueError("No project files returned.")
        if len(files_raw) > MAX_PROJECT_FILES:
            raise ValueError("The model returned too many files.")
        files = [GeneratedFile.model_validate(item) for item in files_raw]
        paths = [item.path for item in files]
        if len(set(paths)) != len(paths):
            raise ValueError("The model returned duplicate file paths.")
        total_bytes = sum(len(item.content.encode("utf-8")) for item in files)
        if total_bytes > MAX_PROJECT_BYTES:
            raise ValueError("Generated project exceeds the size limit.")
        return {
            "project_name": str(result.get("project_name") or request.project_name)[:80],
            "summary": str(result.get("summary") or "Project files generated. Review them before running.")[:1200],
            "files": [item.model_dump() for item in files],
            "file_count": len(files),
            "total_bytes": total_bytes,
            "saved": False,
            "notice": "Generated files are returned for review. They are not executed or saved automatically.",
        }
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=502, detail=f"Could not validate the generated project: {exc}") from exc
