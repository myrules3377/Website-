import os
from pathlib import Path
from typing import Optional
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

WORKSPACE = Path(os.getenv("WORKSPACE_ROOT", "./workspace")).resolve()
MODEL_URL = os.getenv("LOCAL_MODEL_URL", "http://127.0.0.1:8080/v1").rstrip("/")
MODEL_NAME = os.getenv("LOCAL_MODEL_NAME", "local-coder")
app = FastAPI(title="MY OWN AI CODE STUDIO Local Engine", version="0.1.0")
allowed = os.getenv("STUDIO_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in allowed.split(",") if x.strip()], allow_methods=["GET", "POST", "PUT"], allow_headers=["Content-Type"])

class FileWrite(BaseModel):
    path: str = Field(min_length=1, max_length=240)
    content: str = Field(max_length=1_000_000)

class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    language: str = Field(default="text", max_length=40)
    current_file: str = Field(default="untitled", max_length=240)
    current_code: str = Field(default="", max_length=100_000)

def safe_path(relative: str) -> Path:
    candidate = (WORKSPACE / relative).resolve()
    if candidate != WORKSPACE and WORKSPACE not in candidate.parents:
        raise HTTPException(status_code=400, detail="Path is outside the workspace.")
    return candidate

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
    payload = {
        "model": MODEL_NAME,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": "You are a careful coding assistant. Return only the complete replacement source code for the requested file. Do not claim to run or test code. Do not include markdown fences."},
            {"role": "user", "content": f"File: {request.current_file}\nLanguage: {request.language}\nInstruction: {request.prompt}\nCurrent source:\n{request.current_code}"}
        ]
    }
    try:
        async with httpx.AsyncClient(timeout=180) as client:
            response = await client.post(f"{MODEL_URL}/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()
            code = data["choices"][0]["message"]["content"]
            if not isinstance(code, str) or not code.strip():
                raise ValueError("Empty model output")
            return {"code": code.strip()}
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="Local model is unavailable or returned an invalid response. Start a compatible local model server and retry.") from exc
