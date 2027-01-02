"""Bounded Docker-based runner for untrusted curriculum Python examples.

The runner mounts no host paths, disables networking, drops capabilities, uses a
non-root user, read-only root filesystem, resource limits, and a hard timeout.
It is an optional CI/development verifier; it is never part of model inference.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from dataclasses import asdict, dataclass
from typing import Any

DEFAULT_IMAGE = "python:3.11-slim"
MAX_SOURCE_BYTES = 16_384
MAX_OUTPUT_BYTES = 16_384
DEFAULT_TIMEOUT_SECONDS = 10

_RUNNER = (
    "import sys; "
    "source = sys.stdin.read(); "
    "exec(compile(source, '<curriculum>', 'exec'), {'__name__': '__main__'})"
)


@dataclass(frozen=True)
class SandboxResult:
    status: str
    returncode: int | None
    stdout: str
    stderr: str
    reason: str | None = None


def run_python(
    source: str,
    *,
    image: str = DEFAULT_IMAGE,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> SandboxResult:
    if not isinstance(source, str) or not source.strip():
        return SandboxResult("REJECTED", None, "", "", "Source must be non-empty text.")
    if len(source.encode("utf-8")) > MAX_SOURCE_BYTES:
        return SandboxResult("REJECTED", None, "", "", "Source exceeds the configured size limit.")
    if not 1 <= timeout_seconds <= 10:
        return SandboxResult("REJECTED", None, "", "", "Timeout must be between 1 and 10 seconds.")
    if not shutil.which("docker"):
        return SandboxResult("UNAVAILABLE", None, "", "", "Docker is not installed.")
    command = [
        "docker", "run", "--rm", "-i",
        "--network", "none",
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--pids-limit", "16",
        "--memory", "128m",
        "--cpus", "0.5",
        "--user", "65534:65534",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=8m",
        image,
        "python", "-I", "-S", "-c", _RUNNER,
    ]
    try:
        completed = subprocess.run(
            command,
            input=source,
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return SandboxResult("TIMEOUT", None, "", "", "Execution exceeded the hard timeout.")
    except OSError:
        return SandboxResult("UNAVAILABLE", None, "", "", "Docker execution could not be started.")

    stdout = completed.stdout[:MAX_OUTPUT_BYTES]
    stderr = completed.stderr[:MAX_OUTPUT_BYTES]
    if len(completed.stdout) > MAX_OUTPUT_BYTES or len(completed.stderr) > MAX_OUTPUT_BYTES:
        return SandboxResult("OUTPUT_LIMIT", completed.returncode, stdout, stderr, "Output exceeded the configured limit.")
    return SandboxResult(
        "PASS" if completed.returncode == 0 else "FAIL",
        completed.returncode,
        stdout,
        stderr,
        None if completed.returncode == 0 else "Sandbox process returned a non-zero exit code.",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a bounded Python sandbox smoke test.")
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args()
    if not args.smoke_test:
        parser.error("Only --smoke-test is supported from the command line.")
    result = run_python("print('isolated-sandbox-ok')\n")
    print(json.dumps(asdict(result), ensure_ascii=False, indent=2))
    return 0 if result.status == "PASS" and result.stdout.strip() == "isolated-sandbox-ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
