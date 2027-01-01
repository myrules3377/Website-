"""Resumable, fail-closed repository licence collection for Phase 6.

The index is checkpointed atomically so GitHub Actions cache restores can resume
after API rate limits without treating incomplete lookups as licence approval.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Iterable

RETRYABLE = {"PENDING_RATE_LIMIT", "HTTP_ERROR", "FETCH_ERROR", "RATE_LIMITED_OR_RETRY_FAILED", "RATE_LIMITED"}


def _safe_filename(repo: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", repo)
    suffix = hashlib.sha256(repo.encode("utf-8")).hexdigest()[:16]
    return f"{safe}-{suffix}.LICENSE"


def _load_index(path: Path) -> dict[str, dict]:
    rows: dict[str, dict] = {}
    if not path.is_file():
        return rows
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Malformed licence index at line {line_number}") from exc
            repo = item.get("repo_name") if isinstance(item, dict) else None
            if not isinstance(repo, str) or not repo:
                raise ValueError(f"Invalid repo_name at licence index line {line_number}")
            rows[repo] = item
    return rows


def _write_index(path: Path, rows: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        for repo in sorted(rows):
            stream.write(json.dumps(rows[repo], ensure_ascii=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def _fetch_one(repo: str, token: str, licence_dir: Path, timeout: int) -> dict:
    if repo.count("/") != 1 or any(part in {"", ".", ".."} for part in repo.split("/")):
        return {"repo_name": repo, "status": "INVALID_REPO_NAME"}
    url = "https://api.github.com/repos/" + repo + "/license"
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Authorization": "Bearer " + token,
    }
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {"repo_name": repo, "status": "NO_LICENSE_FOUND", "http_status": 404}
        if exc.code in {403, 429} and (
            exc.code == 429 or exc.headers.get("X-RateLimit-Remaining") == "0"
            or exc.headers.get("Retry-After")
        ):
            return {
                "repo_name": repo, "status": "PENDING_RATE_LIMIT",
                "http_status": exc.code,
                "rate_limit_reset": exc.headers.get("X-RateLimit-Reset"),
                "retry_after": exc.headers.get("Retry-After"),
            }
        return {"repo_name": repo, "status": "HTTP_ERROR", "http_status": exc.code}
    except (OSError, TimeoutError, json.JSONDecodeError) as exc:
        return {"repo_name": repo, "status": "FETCH_ERROR", "error_type": type(exc).__name__}

    licence = payload.get("license") or {}
    encoded = payload.get("content", "")
    try:
        body = base64.b64decode(encoded, validate=True).decode("utf-8", errors="strict") if encoded else ""
    except (ValueError, UnicodeDecodeError):
        body = ""
    filename = _safe_filename(repo)
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest() if body else None
    if body:
        target = licence_dir / filename
        temporary = target.with_suffix(target.suffix + ".tmp")
        temporary.write_text(body, encoding="utf-8")
        temporary.replace(target)
    return {
        "repo_name": repo,
        "status": "LICENSE_FOUND" if body else "LICENSE_METADATA_ONLY",
        "spdx_id": licence.get("spdx_id"),
        "license_name": licence.get("name"),
        "license_url": licence.get("url"),
        "html_url": payload.get("html_url"),
        "download_url": payload.get("download_url"),
        "path": payload.get("path"),
        "license_file_saved": bool(body),
        "license_file_sha256": digest,
    }


def collect_licences(
    repositories: Iterable[str],
    licence_dir: Path,
    token: str,
    *,
    checkpoint_every: int = 25,
    request_delay_seconds: float = 0.2,
    timeout_seconds: int = 20,
    max_total_rate_limit_wait_seconds: int = 0,
) -> list[dict]:
    """Resume missing/retryable lookups; never infer a licence from repository metadata."""
    if not token:
        raise ValueError("A GitHub token is required for complete repository licence collection")
    if checkpoint_every < 1 or request_delay_seconds < 0 or timeout_seconds < 1 or max_total_rate_limit_wait_seconds < 0:
        raise ValueError("Invalid checkpoint, delay, timeout, or rate-limit wait configuration")
    licence_dir.mkdir(parents=True, exist_ok=True)
    index_path = licence_dir / "repository-licence-index.jsonl"
    rows = _load_index(index_path)
    ordered = sorted(set(repositories))
    terminal = {"LICENSE_FOUND", "LICENSE_METADATA_ONLY", "NO_LICENSE_FOUND", "INVALID_REPO_NAME"}
    processed_this_run = 0
    total_rate_limit_waited = 0

    for repo in ordered:
        previous = rows.get(repo)
        if previous and previous.get("status") in terminal:
            if previous.get("status") != "LICENSE_FOUND" or (
                previous.get("license_file_saved") is True
                and (licence_dir / _safe_filename(repo)).is_file()
            ):
                continue

        previous_attempts = int(previous.get("transient_attempts", 0)) if previous else 0
        item = _fetch_one(repo, token, licence_dir, timeout_seconds)
        transient_attempts = previous_attempts + int(item["status"] in {"HTTP_ERROR", "FETCH_ERROR"})
        while item["status"] == "PENDING_RATE_LIMIT":
            retry_after = item.get("retry_after")
            reset_at = item.get("rate_limit_reset")
            if isinstance(retry_after, str) and retry_after.isdigit():
                wait_seconds = int(retry_after) + 2
            elif isinstance(reset_at, str) and reset_at.isdigit():
                wait_seconds = max(2, int(reset_at) - int(time.time()) + 2)
            else:
                break
            remaining_wait = max_total_rate_limit_wait_seconds - total_rate_limit_waited
            if wait_seconds > remaining_wait:
                break
            print(f"GitHub API rate limit reached; safely waiting {wait_seconds}s before retrying {repo}.")
            time.sleep(wait_seconds)
            total_rate_limit_waited += wait_seconds
            item = _fetch_one(repo, token, licence_dir, timeout_seconds)
        while item["status"] in {"HTTP_ERROR", "FETCH_ERROR"} and transient_attempts < 3:
            delay = min(30, 2 ** transient_attempts)
            print(f"Transient licence lookup failure for {repo}; retry {transient_attempts + 1}/3 in {delay}s.")
            time.sleep(delay)
            item = _fetch_one(repo, token, licence_dir, timeout_seconds)
            if item["status"] in {"HTTP_ERROR", "FETCH_ERROR"}:
                transient_attempts += 1
        item["transient_attempts"] = transient_attempts
        rows[repo] = item
        processed_this_run += 1
        if processed_this_run % checkpoint_every == 0:
            _write_index(index_path, rows)
            print(f"Licence audit checkpoint: {len(rows)}/{len(ordered)} repositories indexed")
        if item["status"] == "PENDING_RATE_LIMIT":
            print("GitHub API rate limit remains active; remaining repositories are left pending for the next cached run.")
            break
        if request_delay_seconds:
            time.sleep(request_delay_seconds)

    for repo in ordered:
        rows.setdefault(repo, {"repo_name": repo, "status": "PENDING_RATE_LIMIT"})
    _write_index(index_path, rows)
    return [rows[repo] for repo in sorted(rows) if repo in set(ordered)]
