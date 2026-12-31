"""Dependency and constrained execution checks for generated Phase 6 Python code."""
from __future__ import annotations

import ast
import inspect
import json
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
import sys
from typing import Mapping


def validate_python_dependencies(files: Mapping[str, str]) -> dict:
    """Allow only Python stdlib imports and modules included in the generated project."""
    local_modules = set()
    for relative in files:
        path = PurePosixPath(relative)
        if path.suffix == ".py":
            module = str(path.with_suffix("")).replace("/", ".")
            if module.endswith(".__init__"):
                module = module[: -len(".__init__")]
            local_modules.add(module)
            local_modules.add(module.split(".")[0])
    imports = []
    errors = []
    for filename, source in files.items():
        if not filename.endswith(".py"):
            continue
        try:
            tree = ast.parse(source, filename=filename)
        except SyntaxError as exc:
            errors.append(f"{filename}: syntax error at line {exc.lineno}: {exc.msg}")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    base = filename.rsplit("/", 1)[0].replace("/", ".") if "/" in filename else ""
                    module = (base + "." if base else "") + (node.module or "")
                    names = [module]
                else:
                    names = [node.module or ""]
            else:
                continue
            for name in names:
                root = name.split(".", 1)[0]
                imports.append({"file": filename, "module": name})
                if root and root not in sys.stdlib_module_names and root not in local_modules:
                    errors.append(f"{filename}: undeclared third-party or unresolved import {name!r}")
    return {
        "status": "passed" if not errors else "failed",
        "imports": imports,
        "errors": errors,
        "policy": "Python standard library and generated-project-local modules only; no network-installed dependencies.",
    }


def execute_long_code_sandbox(source: str, *, timeout_seconds: int = 240) -> dict:
    """Import generated Python in a no-network, non-root, resource-limited Docker sandbox."""
    harness = """import json
import sys
sys.path.insert(0, "/workspace")
import generated_long_code as target
assert callable(getattr(target, "main", None)), "generated module must expose main()"
result = target.main()
json.dumps(result, ensure_ascii=False)
print(json.dumps({"main_executed": True, "return_type": type(result).__name__}))
"""
    with tempfile.TemporaryDirectory(prefix="phase6-long-code-") as temporary:
        root = Path(temporary).resolve()
        (root / "generated_long_code.py").write_text(source, encoding="utf-8")
        (root / "test_generated_long_code.py").write_text(harness, encoding="utf-8")
        root.chmod(0o755)
        command = [
            "docker", "run", "--rm", "--network", "none", "--read-only",
            "--user", "65534:65534", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges", "--pids-limit", "64",
            "--memory", "512m", "--cpus", "1",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
            "--mount", f"type=bind,src={root},dst=/workspace,readonly",
            "python:3.11-slim", "python", "-I", "-S", "-B",
            "/workspace/test_generated_long_code.py",
        ]
        try:
            result = subprocess.run(command, capture_output=True, text=True,
                                    timeout=timeout_seconds, check=False)
            return {
                "status": "passed" if result.returncode == 0 else "failed",
                "return_code": result.returncode,
                "stdout": result.stdout[-12000:],
                "stderr": result.stderr[-12000:],
                "command": command,
                "network": "none",
                "user": "65534:65534",
                "read_only_project_mount": True,
                "resource_limits": {"memory": "512m", "cpus": 1, "pids": 64},
            }
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"status": "failed", "error": f"{type(exc).__name__}: {exc}", "command": command}
