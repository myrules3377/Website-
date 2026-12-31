"""Dependency and constrained execution checks for generated Phase 6 Python code."""
from __future__ import annotations

import ast
import json
import os
import selectors
import subprocess
import tempfile
import time
from pathlib import Path, PurePosixPath
import sys
from typing import Mapping


PYTHON_SANDBOX_IMAGE = "python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d"


def create_docker_cidfile() -> Path:
    """Reserve a unique cidfile path that Docker can create atomically."""
    descriptor, name = tempfile.mkstemp(prefix="phase6-docker-cid-")
    os.close(descriptor)
    path = Path(name)
    path.unlink()
    return path


def cleanup_docker_container(cidfile: Path) -> None:
    """Force-remove a sandbox container even when its Docker client timed out."""
    try:
        container_id = cidfile.read_text(encoding="ascii").strip()
        if container_id and len(container_id) == 64 and all(
            char in "0123456789abcdef" for char in container_id
        ):
            subprocess.run(
                ["docker", "rm", "--force", container_id],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=15,
                check=False,
            )
    except (OSError, UnicodeDecodeError, subprocess.TimeoutExpired):
        pass
    finally:
        try:
            cidfile.unlink(missing_ok=True)
        except OSError:
            pass


def run_bounded_subprocess(
    command: list[str], *, timeout_seconds: int, max_output_bytes: int = 12_000
) -> dict:
    """Drain process pipes while retaining only a bounded amount of each stream."""
    if timeout_seconds <= 0 or max_output_bytes <= 0:
        raise ValueError("timeout_seconds and max_output_bytes must be positive")
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    selector = selectors.DefaultSelector()
    retained = {"stdout": bytearray(), "stderr": bytearray()}
    truncated = {"stdout": False, "stderr": False}
    for name, stream in (("stdout", process.stdout), ("stderr", process.stderr)):
        if stream is None:
            continue
        os.set_blocking(stream.fileno(), False)
        selector.register(stream, selectors.EVENT_READ, name)

    deadline = time.monotonic() + timeout_seconds
    timed_out = False
    killed_at = None
    try:
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0 and not timed_out:
                timed_out = True
                killed_at = time.monotonic()
                if process.poll() is None:
                    process.kill()
            events = selector.select(timeout=0.1)
            for key, _ in events:
                name = key.data
                try:
                    chunk = os.read(key.fd, 65_536)
                except BlockingIOError:
                    continue
                if not chunk:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                if len(chunk) >= max_output_bytes:
                    retained[name][:] = chunk[-max_output_bytes:]
                    truncated[name] = True
                    continue
                overflow = len(retained[name]) + len(chunk) - max_output_bytes
                if overflow > 0:
                    del retained[name][:overflow]
                    truncated[name] = True
                retained[name].extend(chunk)
            if timed_out and killed_at is not None and time.monotonic() - killed_at > 5:
                for key in list(selector.get_map().values()):
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                break
        return_code = process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        if process.poll() is None:
            process.kill()
        return_code = process.wait()
        timed_out = True
    finally:
        selector.close()
        for stream in (process.stdout, process.stderr):
            if stream is not None and not stream.closed:
                stream.close()
    return {
        "return_code": return_code,
        "stdout": retained["stdout"].decode("utf-8", errors="replace"),
        "stderr": retained["stderr"].decode("utf-8", errors="replace"),
        "timed_out": timed_out,
        "output_truncated": truncated,
        "max_output_bytes_per_stream": max_output_bytes,
    }


def validate_python_dependencies(files: Mapping[str, str]) -> dict:
    """Allow only real Python stdlib modules and exact generated-project modules."""
    local_modules: set[str] = set()
    local_packages: set[str] = set()
    for relative in files:
        path = PurePosixPath(relative)
        if path.suffix != ".py":
            continue
        parts = path.with_suffix("").parts
        if parts[-1] == "__init__":
            module_parts = parts[:-1]
        else:
            module_parts = parts
        if module_parts:
            local_modules.add(".".join(module_parts))
        for index in range(1, len(path.parts)):
            local_packages.add(".".join(path.parts[:index]))

    imports = []
    errors = []

    def is_allowed_module(name: str) -> bool:
        if not name:
            return True
        root = name.split(".", 1)[0]
        if root in sys.stdlib_module_names:
            return True
        return name in local_modules or name in local_packages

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
                    path = PurePosixPath(filename)
                    package_parts = path.parent.parts
                    levels_up = node.level - 1
                    if levels_up > len(package_parts):
                        errors.append(f"{filename}: relative import exceeds the package root")
                        continue
                    base_parts = package_parts[: len(package_parts) - levels_up]
                    module_parts = list(base_parts)
                    if node.module:
                        module_parts.extend(node.module.split("."))
                    module = ".".join(module_parts)
                else:
                    module = node.module or ""
                names = [module]
            else:
                continue

            for name in names:
                imports.append({"file": filename, "module": name})
                if name and not is_allowed_module(name):
                    errors.append(f"{filename}: undeclared third-party or unresolved import {name!r}")

    return {
        "status": "passed" if not errors else "failed",
        "imports": imports,
        "errors": errors,
        "policy": "Python standard library and exact generated-project modules/packages only; no network-installed dependencies.",
    }


def long_code_contract_harness() -> str:
    """Independent behavioral tests for the long-code public API."""
    return """
import json
import sys
import unittest
sys.path.insert(0, "/workspace")
import generated_long_code as target

class RequiredDeveloperToolkitContracts(unittest.TestCase):
    def test_normalize_whitespace(self):
        self.assertEqual(target.normalize_whitespace("  alpha\t beta\n gamma  "), "alpha beta gamma")
        self.assertEqual(target.normalize_whitespace(""), "")
    def test_slugify(self):
        self.assertEqual(target.slugify("Hello, World!"), "hello-world")
        self.assertEqual(target.slugify("  A__B  "), "a-b")
    def test_chunk_text(self):
        self.assertEqual(target.chunk_text("abcdefg", 3), ["abc", "def", "g"])
        self.assertEqual(target.chunk_text("", 3), [])
        with self.assertRaises(ValueError): target.chunk_text("abc", 0)
    def test_safe_divide(self):
        self.assertEqual(target.safe_divide(7, 2), 3.5)
        self.assertIsNone(target.safe_divide(4, 0))
    def test_deep_merge_dicts(self):
        self.assertEqual(target.deep_merge_dicts({"a": {"x": 1, "y": 2}}, {"a": {"y": 9, "z": 3}}), {"a": {"x": 1, "y": 9, "z": 3}})
        self.assertEqual(target.deep_merge_dicts({"a": 1}, {"a": 2}), {"a": 2})
    def test_parse_key_value_lines(self):
        self.assertEqual(target.parse_key_value_lines("# comment\na = one\nb=two=three\n\na=last"), {"a": "last", "b": "two=three"})
    def test_is_palindrome(self):
        self.assertTrue(target.is_palindrome("A man, a plan, a canal: Panama!"))
        self.assertFalse(target.is_palindrome("developer toolkit"))
    def test_unique_preserve_order(self):
        self.assertEqual(target.unique_preserve_order([3, 1, 3, 2, 1]), [3, 1, 2])
        self.assertEqual(target.unique_preserve_order([]), [])
    def test_main_is_json_serializable(self):
        self.assertTrue(callable(getattr(target, "main", None)))
        json.dumps(target.main(), ensure_ascii=False)

if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RequiredDeveloperToolkitContracts)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful(): raise SystemExit(1)
    print(json.dumps({"semantic_contracts": result.testsRun, "status": "passed"}))
"""
def execute_long_code_sandbox(source: str, *, timeout_seconds: int = 240) -> dict:
    """Import generated Python in a no-network, non-root, resource-limited Docker sandbox."""
    harness = long_code_contract_harness()
    with tempfile.TemporaryDirectory(prefix="phase6-long-code-") as temporary:
        root = Path(temporary).resolve()
        (root / "generated_long_code.py").write_text(source, encoding="utf-8")
        (root / "test_generated_long_code.py").write_text(harness, encoding="utf-8")
        root.chmod(0o755)
        cidfile = create_docker_cidfile()
        command = [
            "docker", "run", "--rm", "--cidfile", str(cidfile), "--network", "none", "--read-only",
            "--user", "65534:65534", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges", "--pids-limit", "64",
            "--memory", "512m", "--cpus", "1",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
            "--mount", f"type=bind,src={root},dst=/workspace,readonly",
            PYTHON_SANDBOX_IMAGE, "python", "-I", "-S", "-B",
            "/workspace/test_generated_long_code.py",
        ]
        try:
            result = run_bounded_subprocess(command, timeout_seconds=timeout_seconds)
            return {
                "status": "passed" if result["return_code"] == 0 and not result["timed_out"] else "failed",
                **result,
                "command": command,
                "network": "none",
                "user": "65534:65534",
                "read_only_project_mount": True,
                "resource_limits": {"memory": "512m", "cpus": 1, "pids": 64},
            }
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"status": "failed", "error": f"{type(exc).__name__}: {exc}", "command": command}
        finally:
            cleanup_docker_container(cidfile)
