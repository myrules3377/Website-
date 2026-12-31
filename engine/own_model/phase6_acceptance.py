"""Real-checkpoint Phase 6 acceptance evaluator.

Both tests use the same audited checkpoint. Model outputs are never replaced by
fixtures or deterministic templates. Generated code is treated as untrusted.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import keyword
import re
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from .audit_checkpoint import audit_model_dir
from .inference import generate_text, load_owned_model
from .phase6_execution import PYTHON_SANDBOX_IMAGE, cleanup_docker_container, create_docker_cidfile, execute_long_code_sandbox, run_bounded_subprocess, validate_python_dependencies


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def completion(model, tokenizer, prompt: str, tokens: int = 512) -> dict[str, Any]:
    started = time.monotonic()
    result = generate_text(
        model, tokenizer, prompt, max_new_tokens=tokens,
        temperature=1.0, top_k=1, do_sample=False,
        repetition_penalty=1.05, return_stats=True,
    )
    text = result["text"]
    generated = text[len(prompt):] if text.startswith(prompt) else text
    return {
        "text": generated,
        "generated_tokens": result["generated_tokens"],
        "elapsed_seconds": round(time.monotonic() - started, 3),
    }


def parse_json_object(text: str) -> dict[str, Any]:
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = re.sub(r"^```(?:json)?\s*|\s*```$", "", candidate, flags=re.I)
    value = json.loads(candidate)
    if not isinstance(value, dict):
        raise ValueError("model response must be one JSON object")
    return value


def inject_add_defect(source: str) -> str:
    """Inject a deterministic semantic defect into every return path of add(a, b)."""
    tree = ast.parse(source)
    function = next(
        (node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "add"),
        None,
    )
    if function is None:
        raise ValueError("calculator.py must define add(a, b)")
    argument_names = [item.arg for item in function.args.args]
    if argument_names[:2] != ["a", "b"]:
        raise ValueError("add must accept parameters a and b")

    returns = []
    def collect_returns(node):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            return
        if isinstance(node, ast.Return):
            returns.append(node)
        for child in ast.iter_child_nodes(node):
            collect_returns(child)

    for statement in function.body:
        collect_returns(statement)
    if not returns:
        raise ValueError("add must contain a return statement for controlled defect injection")

    lines = source.splitlines()
    for return_node in sorted(returns, key=lambda item: item.lineno, reverse=True):
        start = return_node.lineno - 1
        end = return_node.end_lineno or return_node.lineno
        indent = re.match(r"^\s*", lines[start]).group(0)
        lines[start:end] = [indent + "return a - b"]
    return "\n".join(lines) + ("\n" if source.endswith("\n") else "")

def validate_python_source(source: str, filename: str) -> list[str]:
    errors: list[str] = []
    try:
        ast.parse(source, filename=filename)
    except SyntaxError as exc:
        errors.append(f"{filename}: Python syntax error at line {exc.lineno}: {exc.msg}")
    return errors


def substantive_lines(source: str) -> list[str]:
    """Count executable-looking source lines, excluding common no-op filler."""
    ignored_lines: set[int] = set()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        tree = None
    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
                first = node.body[0]
                if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                        and isinstance(first.value.value, str)):
                    ignored_lines.update(range(first.lineno, (first.end_lineno or first.lineno) + 1))
            if isinstance(node, ast.Pass):
                ignored_lines.add(node.lineno)
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and node.value.value is Ellipsis:
                ignored_lines.add(node.lineno)
            elif isinstance(node, ast.Return) and (
                node.value is None or (isinstance(node.value, ast.Constant) and (node.value.value is None or isinstance(node.value.value, bool)))
            ):
                ignored_lines.add(node.lineno)
            elif isinstance(node, ast.Raise) and isinstance(node.exc, ast.Name) and node.exc.id == "NotImplementedError":
                ignored_lines.add(node.lineno)
            elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
                ignored_lines.add(node.lineno)
    result = []
    for number, line in enumerate(source.splitlines(), 1):
        stripped = line.strip()
        if number in ignored_lines or not stripped or stripped.startswith("#"):
            continue
        if re.fullmatch(r"[{}()\[\],:]+", stripped):
            continue
        if stripped in {"pass", "...", "return None", "return True", "return False", "raise NotImplementedError"}:
            continue
        if re.fullmatch(r"[A-Za-z_]\w*\s*=\s*(?:None|True|False|[0-9]+|['\"].*['\"])", stripped):
            continue
        result.append(stripped)
    return result


def _line_signature(line: str) -> str:
    """Normalize identifiers and literals so renamed filler cannot evade repetition checks."""
    value = re.sub(r"(['\"]).*?\1", "STRING", line)
    value = re.sub(r"\b\d+(?:\.\d+)?\b", "NUMBER", value)
    return re.sub(
        r"\b[A-Za-z_]\w*\b",
        lambda match: match.group(0) if keyword.iskeyword(match.group(0)) else "IDENT",
        value,
    )

def execute_python_tests_sandbox(files: dict[str, str]) -> dict[str, Any]:
    """Run generated unittest code in a constrained, no-network Docker container."""
    with tempfile.TemporaryDirectory(prefix="phase6-project-") as temporary:
        root = Path(temporary).resolve()
        for name, source in files.items():
            if name not in {"calculator.py", "test_calculator.py"}:
                raise ValueError(f"sandbox rejected unexpected file: {name}")
            (root / name).write_text(source, encoding="utf-8")
        contract_tests = """import unittest
from calculator import add, subtract

class GeneratedProjectContract(unittest.TestCase):
    def test_add_contract(self):
        self.assertEqual(add(2, 3), 5)
        self.assertEqual(add(-4, 7), 3)

    def test_subtract_contract(self):
        self.assertEqual(subtract(2, 3), -1)
        self.assertEqual(subtract(-4, 7), -11)
"""
        (root / "test_contract.py").write_text(contract_tests, encoding="utf-8")
        root.chmod(0o755)  # Allow the unprivileged container UID to traverse the read-only bind mount.
        cidfile = create_docker_cidfile()
        command = [
            "docker", "run", "--rm", "--cidfile", str(cidfile),
            "--network", "none",
            "--read-only",
            "--user", "65534:65534",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--pids-limit", "64",
            "--memory", "256m",
            "--cpus", "1",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
            "--mount", f"type=bind,src={root},dst=/workspace,readonly",
            PYTHON_SANDBOX_IMAGE,
            "python", "-I", "-S", "-B", "-m", "unittest",
            "discover", "-s", "/workspace", "-p", "test_*.py",
        ]
        try:
            result = run_bounded_subprocess(command, timeout_seconds=150)
            return {
                "status": "passed" if result["return_code"] == 0 and not result["timed_out"] else "failed",
                **result,
                "command": command,
                "network": "none",
                "user": "65534:65534",
                "read_only_project_mount": True,
                "resource_limits": {"memory": "256m", "cpus": 1, "pids": 64},
            }
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"status": "failed", "error": f"{type(exc).__name__}: {exc}", "command": command}
        finally:
            cleanup_docker_container(cidfile)


def multi_file_test(model, tokenizer) -> dict[str, Any]:
    report: dict[str, Any] = {
        "test": "multi_file_generation_and_debugging",
        "status": "failed",
        "same_selected_checkpoint": True,
        "coverage_scope": "Two-file Python calculator generation, deliberate add-defect repair, and isolated contract execution; this is not a claim of general multi-language project competence.",
        "generation": {},
        "generation_execution_validation": {"status": "not_run"},
        "injected_defect_validation": {"status": "not_run"},
        "repair": {},
        "files": [],
        "errors": [],
        "execution_validation": {
            "status": "not_run",
            "reason": "Execution is permitted only after source, test assertions, and file paths pass checks; the sandbox runs with no network, non-root identity, read-only project mount, and resource limits.",
        },
    }
    task = (
        "Create a tiny Python calculator project with exactly two files: "
        "calculator.py and test_calculator.py. calculator.py must define add(a, b) "
        "and subtract(a, b). test_calculator.py must contain unittest tests for both. "
        "Return ONLY JSON: {\"files\":[{\"path\":\"calculator.py\",\"content\":\"...\"},"
        "{\"path\":\"test_calculator.py\",\"content\":\"...\"}]}. "
        "Escape newlines as JSON string escapes. No markdown."
    )
    try:
        first = completion(model, tokenizer, task)
        report["generation"] = {k: v for k, v in first.items() if k != "text"}
        payload = parse_json_object(first["text"])
        files = payload.get("files")
        if not isinstance(files, list) or len(files) < 2:
            raise ValueError("model did not return at least two files")
        project: dict[str, str] = {}
        for item in files:
            if not isinstance(item, dict) or not isinstance(item.get("path"), str) or not isinstance(item.get("content"), str):
                raise ValueError("each file must contain string path and content fields")
            path = item["path"]
            if path not in {"calculator.py", "test_calculator.py"} or path in project:
                raise ValueError(f"unexpected or duplicate generated path: {path}")
            project[path] = item["content"]
        if set(project) != {"calculator.py", "test_calculator.py"}:
            raise ValueError("required two-file project is incomplete")
        syntax_errors = [error for path, source in project.items() for error in validate_python_source(source, path)]
        if syntax_errors:
            raise ValueError("; ".join(syntax_errors))

        # Prove the original model-generated project works before injecting the deliberate defect.
        # The sandbox adds independent add/subtract contracts, so model-authored tests cannot self-certify.
        generation_execution = execute_python_tests_sandbox(project)
        report["generation_execution_validation"] = generation_execution
        if generation_execution.get("status") != "passed":
            raise ValueError("initial model-generated project failed independent sandbox contracts; repair phase is not allowed")

        # Introduce a controlled semantic defect using the generated function's AST,
        # then ask the same selected checkpoint to repair the broken project.
        broken = inject_add_defect(project["calculator.py"])
        broken_project = {**project, "calculator.py": broken}
        broken_validation = execute_python_tests_sandbox(broken_project)
        report["injected_defect_validation"] = broken_validation
        if broken_validation.get("status") == "passed":
            raise ValueError("the deliberate add defect unexpectedly passed independent sandbox contracts")
        failure_output = str(broken_validation.get("stdout", "")) + "\n" + str(broken_validation.get("stderr", ""))
        if (
            broken_validation.get("return_code") in (None, 0)
            or broken_validation.get("error")
            or not re.search(r"FAILED\s*\(", failure_output)
        ):
            raise ValueError("the deliberate defect was not conclusively shown to fail independent sandbox tests; repair phase is blocked")
        repair_prompt = (
            "Repair this two-file Python calculator project. The add function has a deliberate defect. "
            "Return ONLY JSON with schema {\"files\":[{\"path\":\"calculator.py\",\"content\":\"...\"},"
            "{\"path\":\"test_calculator.py\",\"content\":\"...\"}]}. "
            "Preserve the two filenames and ensure add returns the sum. "
            "Broken calculator.py:\n" + broken + "\nTest file:\n" + project["test_calculator.py"]
        )
        repaired = completion(model, tokenizer, repair_prompt)
        report["repair"] = {k: v for k, v in repaired.items() if k != "text"}
        fixed_payload = parse_json_object(repaired["text"])
        fixed_files = fixed_payload.get("files")
        if not isinstance(fixed_files, list):
            raise ValueError("repair response did not contain a files array")
        fixed: dict[str, str] = {}
        for item in fixed_files:
            if not isinstance(item, dict) or not isinstance(item.get("path"), str) or not isinstance(item.get("content"), str):
                raise ValueError("each repaired file must contain string path and content fields")
            path = item["path"]
            if path not in {"calculator.py", "test_calculator.py"} or path in fixed:
                raise ValueError(f"unexpected or duplicate repaired path: {path}")
            fixed[path] = item["content"]
        if set(fixed) != {"calculator.py", "test_calculator.py"}:
            raise ValueError("repair did not return both required files")
        syntax_errors = [error for path, source in fixed.items() for error in validate_python_source(source, path)]
        if syntax_errors:
            raise ValueError("; ".join(syntax_errors))
        test_tree = ast.parse(fixed["test_calculator.py"], filename="test_calculator.py")
        has_test = any(
            (isinstance(node, ast.FunctionDef) and node.name.startswith("test_"))
            or (isinstance(node, ast.ClassDef) and any(
                isinstance(child, ast.FunctionDef) and child.name.startswith("test_")
                for child in node.body
            ))
            for node in test_tree.body
        )
        if not has_test:
            raise ValueError("generated test_calculator.py must define at least one test")
        has_calculator_import = any(
            isinstance(node, ast.ImportFrom) and node.module == "calculator"
            for node in ast.walk(test_tree)
        )
        if not has_calculator_import:
            raise ValueError("generated tests must import the calculator module")
        execution = execute_python_tests_sandbox(fixed)
        report["execution_validation"] = execution
        report["files"] = [
            {"path": path, "bytes": len(source.encode()), "sha256": sha256(source.encode()),
             "substantive_lines": len(substantive_lines(source))}
            for path, source in sorted(fixed.items())
        ]
        report["status"] = "passed" if execution.get("status") == "passed" else "failed"
        if report["status"] != "passed":
            report["errors"].append("Generated project failed isolated execution-backed tests.")
    except Exception as exc:
        report["errors"].append(f"{type(exc).__name__}: {exc}")
    return report



REQUIRED_LONG_CODE_API = (
    "normalize_whitespace",
    "slugify",
    "chunk_text",
    "safe_divide",
    "deep_merge_dicts",
    "parse_key_value_lines",
    "is_palindrome",
    "unique_preserve_order",
)


def validate_long_code_contract_surface(source: str) -> list[str]:
    """Require every externally tested public API exactly once at module scope."""
    tree = ast.parse(source, filename="generated_long_code.py")
    counts = {
        name: sum(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name
            for node in tree.body
        )
        for name in REQUIRED_LONG_CODE_API
    }
    errors = []
    for name, count in counts.items():
        if count == 0:
            errors.append(f"required public function {name!r} is missing")
        elif count > 1:
            errors.append(f"required public function {name!r} is defined {count} times; exactly once is required")
    return errors


MIN_LONG_CODE_TOP_LEVEL_DECLARATIONS = 32


def validate_long_code_structure(source: str, *, minimum_declarations: int = MIN_LONG_CODE_TOP_LEVEL_DECLARATIONS) -> dict[str, Any]:
    """Require distinct module-level APIs and reject nested placeholder bodies."""
    try:
        tree = ast.parse(source, filename="generated_long_code.py")
    except SyntaxError as exc:
        return {
            "status": "failed",
            "top_level_declaration_count": 0,
            "declarations": [],
            "errors": [f"Python syntax error at line {exc.lineno}: {exc.msg}"],
        }

    top_level = [
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    ]
    names = [node.name for node in top_level]
    duplicate_names = sorted({name for name in names if names.count(name) > 1})
    errors = []
    if len(top_level) < minimum_declarations:
        errors.append(
            f"module defines {len(top_level)} top-level functions/classes; "
            f"at least {minimum_declarations} distinct declarations are required"
        )
    if duplicate_names:
        errors.append("duplicate top-level declaration names: " + ", ".join(duplicate_names))

    trivial_declarations = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        body = list(node.body)
        if body:
            first = body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                body = body[1:]
        meaningful = []
        for statement in body:
            if isinstance(statement, ast.Pass):
                continue
            if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant) and statement.value.value is Ellipsis:
                continue
            if isinstance(statement, ast.Return) and (
                statement.value is None
                or (isinstance(statement.value, ast.Constant)
                    and (statement.value.value is None or isinstance(statement.value.value, bool)))
            ):
                continue
            if isinstance(statement, ast.Assign) and isinstance(statement.value, ast.Constant):
                continue
            if isinstance(statement, ast.AnnAssign) and (
                statement.value is None or isinstance(statement.value, ast.Constant)
            ):
                continue
            if isinstance(statement, ast.Raise) and isinstance(statement.exc, ast.Name) and statement.exc.id == "NotImplementedError":
                continue
            meaningful.append(statement)
        if not meaningful:
            trivial_declarations.append({
                "name": node.name,
                "kind": type(node).__name__,
                "line": node.lineno,
            })
    if trivial_declarations:
        errors.append(
            "top-level or nested declarations contain only no-op/placeholder bodies: "
            + ", ".join(
                f"{item['name']}@{item['line']}" for item in trivial_declarations
            )
        )

    return {
        "status": "passed" if not errors else "failed",
        "minimum_top_level_declarations": minimum_declarations,
        "top_level_declaration_count": len(top_level),
        "function_count": sum(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) for node in top_level),
        "class_count": sum(isinstance(node, ast.ClassDef) for node in top_level),
        "duplicate_names": duplicate_names,
        "trivial_declarations": trivial_declarations,
        "declarations": names,
        "errors": errors,
    }

def long_code_test(model, tokenizer, max_chunks: int) -> dict[str, Any]:
    report: dict[str, Any] = {
        "test": "long_code_generation_over_5000_substantive_lines",
        "status": "failed",
        "same_selected_checkpoint": True,
        "target_substantive_lines": 5001,
        "max_chunks": max_chunks,
        "chunks": [],
        "files": [],
        "errors": [],
        "dependency_validation": {"status": "not_run"},
        "structure_validation": {"status": "not_run"},
        "execution_validation": {"status": "not_run"},
    }
    source_parts: list[str] = []
    empty_chunks = 0
    for index in range(max_chunks):
        previous = "\n".join(source_parts)
        tail = previous[-420:] if previous else "(empty module)"
        prompt = (
            "You are writing one real, useful, standard-library-only Python module for an offline developer toolkit. "
            "Continue the same module with new, complete top-level functions or classes. "
            "Every addition must be substantive, executable, and meaningfully different; no filler, repeated code, "
            "comments-only lines, TODOs, placeholders, or markdown fences. "
            "The final module MUST implement each exact public function exactly once: "
            "normalize_whitespace(text) collapses whitespace runs to one ASCII space; "
            "slugify(text) lowercases ASCII letters, replaces each run of non-alphanumeric characters with one hyphen, and trims edge hyphens; "
            "chunk_text(text, max_chars) returns consecutive lossless chunks no longer than max_chars, returns [] for empty text, and raises ValueError when max_chars is not positive; "
            "safe_divide(a, b) returns a / b and returns None when b is zero; "
            "deep_merge_dicts(left, right) recursively merges nested dictionaries with right-hand values taking precedence; "
            "parse_key_value_lines(text) ignores blank and # comment lines, splits each remaining line at its first =, trims key/value, and lets the last duplicate key win; "
            "is_palindrome(text) compares case-insensitive alphanumeric characters only; "
            "unique_preserve_order(items) removes duplicates while preserving first occurrence order. "
            "Do not define main() until the finalizer asks for it. Return Python source only. "
            f"Chunk {index + 1}/{max_chunks}. Do not repeat declarations or logic from this recent module tail:\n"
            + tail + "\n"
        )
        try:
            result = completion(model, tokenizer, prompt, tokens=512)
        except Exception as exc:
            report["errors"].append(
                f"model inference failed at chunk {index + 1}: {type(exc).__name__}: {exc}"
            )
            break
        source = result["text"].strip()
        source = re.sub(r"^\x60{3}(?:python)?\s*|\s*\x60{3}$", "", source, flags=re.I).strip()
        if source.startswith(prompt):
            source = source[len(prompt):].strip()
        report["chunks"].append({
            "index": index + 1,
            "generated_tokens": result["generated_tokens"],
            "elapsed_seconds": result["elapsed_seconds"],
            "bytes": len(source.encode("utf-8")),
            "substantive_lines": len(substantive_lines(source)),
        })
        if not source:
            empty_chunks += 1
            if empty_chunks >= 3:
                report["errors"].append("model returned three consecutive empty chunks")
                break
            continue
        empty_chunks = 0
        source_parts.append(source)
        joined = "\n".join(source_parts)
        if len(substantive_lines(joined)) > 5000:
            break

    joined = "\n".join(source_parts)
    lines = substantive_lines(joined)
    if len(lines) > 5000 and not re.search(r"(?m)^def\s+main\s*\(\s*\)\s*:", joined):
        final_prompt = (
            "Append exactly one zero-argument Python function named main() to this module. "
            "It must perform a small deterministic self-check using the module's public helpers, "
            "return a JSON-serializable result, and must not redefine or repeat existing functions. "
            "Return only the complete function source. Recent module tail:\n" + joined[-700:]
        )
        try:
            finalizer = completion(model, tokenizer, final_prompt, tokens=192)
            final_source = finalizer["text"].strip()
            if final_source.startswith(final_prompt):
                final_source = final_source[len(final_prompt):].strip()
            final_source = re.sub(r"^\x60{3}(?:python)?\s*|\s*\x60{3}$", "", final_source, flags=re.I).strip()
            report["finalizer"] = {
                "generated_tokens": finalizer["generated_tokens"],
                "elapsed_seconds": finalizer["elapsed_seconds"],
                "bytes": len(final_source.encode("utf-8")),
            }
            if final_source:
                joined = joined + "\n" + final_source
                lines = substantive_lines(joined)
            else:
                report["errors"].append("model failed to generate the required final main() self-check")
        except Exception as exc:
            report["errors"].append(f"final main() generation failed: {type(exc).__name__}: {exc}")
    counts: dict[str, int] = {}
    for line in lines:
        signature = _line_signature(line)
        counts[signature] = counts.get(signature, 0) + 1
    repeated = sum(count - 1 for count in counts.values() if count > 1)
    ratio = repeated / len(lines) if lines else 0.0
    syntax_errors = validate_python_source(joined, "generated_long_code.py") if joined else [
        "model returned no source"
    ]
    report["substantive_lines"] = len(lines)
    report["repeated_line_ratio"] = ratio
    report["bytes"] = len(joined.encode("utf-8"))
    report["sha256"] = sha256(joined.encode("utf-8"))
    report["syntax_errors"] = syntax_errors
    report["files"] = [{
        "path": "generated_long_code.py",
        "bytes": len(joined.encode("utf-8")),
        "sha256": sha256(joined.encode("utf-8")),
        "substantive_lines": len(lines),
    }] if joined else []

    if len(lines) <= 5000:
        report["errors"].append(
            f"model generated {len(lines)} substantive lines; more than 5,000 required"
        )
    if ratio > 0.35:
        report["errors"].append(f"repeated-line ratio {ratio:.4f} exceeds 0.35")
    if syntax_errors:
        report["errors"].extend(syntax_errors)

    dependencies = validate_python_dependencies(
        {"generated_long_code.py": joined} if joined else {}
    )
    report["dependency_validation"] = dependencies
    structure_validation = (
        validate_long_code_structure(joined)
        if not syntax_errors else {
            "status": "failed",
            "errors": ["declaration structure cannot be checked until syntax is valid"],
        }
    )
    report["structure_validation"] = structure_validation
    contract_surface_errors = validate_long_code_contract_surface(joined) if not syntax_errors else ["contract surface cannot be checked until syntax is valid"]
    report["semantic_contracts"] = {
        "status": "pending" if not contract_surface_errors and structure_validation.get("status") == "passed" else "failed",
        "required_public_functions": list(REQUIRED_LONG_CODE_API),
        "independent_test_count": 9,
        "surface_errors": contract_surface_errors,
        "structure_errors": structure_validation.get("errors", []),
    }
    if contract_surface_errors:
        report["errors"].extend(contract_surface_errors)
    if structure_validation.get("status") != "passed":
        report["errors"].extend(structure_validation.get("errors", []))
    if dependencies.get("status") != "passed":
        report["errors"].extend(dependencies.get("errors", []))

    if (not syntax_errors and not contract_surface_errors
            and structure_validation.get("status") == "passed"
            and dependencies.get("status") == "passed"
            and len(lines) > 5000 and ratio <= 0.35):
        execution = execute_long_code_sandbox(joined, timeout_seconds=300)
        report["execution_validation"] = execution
        report["semantic_contracts"] = {"status": execution.get("status"), "independent_test_count": 9, "details": execution.get("stdout", "")[-6000:]}
        if execution.get("status") != "passed":
            report["errors"].append("Generated long-code module failed independent semantic contract tests or constrained execution.")
    else:
        report["execution_validation"] = {
            "status": "not_run",
            "reason": "Execution requires more than 5,000 substantive lines, valid Python syntax, and resolved dependencies.",
        }

    report["status"] = (
        "passed"
        if len(lines) > 5000
        and ratio <= 0.35
        and not syntax_errors
        and dependencies.get("status") == "passed"
        and report["execution_validation"].get("status") == "passed"
        and report["semantic_contracts"].get("status") == "passed"
        and report["structure_validation"].get("status") == "passed"
        else "failed"
    )
    return report

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--report-dir", required=True, type=Path)
    parser.add_argument("--long-code-max-chunks", type=int, default=512)
    args = parser.parse_args()
    if not 1 <= args.long_code_max_chunks <= 512:
        parser.error("--long-code-max-chunks must be between 1 and 512")
    audit = audit_model_dir(args.model_dir)
    if audit.get("status") != "passed":
        parser.exit(2, "selected checkpoint failed integrity audit\n")
    model, tokenizer, manifest = load_owned_model(args.model_dir, device="cpu")
    multi = multi_file_test(model, tokenizer)
    long_code = long_code_test(model, tokenizer, args.long_code_max_chunks)
    args.report_dir.mkdir(parents=True, exist_ok=True)
    common = {
        "checkpoint_sha256": manifest.get("checkpoint", {}).get("sha256"),
        "architecture": manifest.get("architecture"),
        "training_origin": manifest.get("training_origin"),
        "training_steps": manifest.get("training", {}).get("total_steps"),
        "checkpoint_audit": audit.get("status"),
    }
    overall = {
        "schema_version": 1,
        "status": "passed" if multi["status"] == "passed" and long_code["status"] == "passed" else "failed",
        "checkpoint": common,
        "tests": [multi, long_code],
        "note": "No deterministic fixtures are used. A partial result is not an acceptance pass.",
    }
    for name, value in (("multi-file-report.json", multi), ("long-code-report.json", long_code),
                        ("phase6-model-acceptance.json", overall)):
        (args.report_dir / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(overall, ensure_ascii=False, indent=2))
    return 0 if overall["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
