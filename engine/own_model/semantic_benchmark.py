"""Execution-backed held-out coding benchmark with constrained runtimes.

Python candidates are restricted to a small AST subset and safe builtins.
JavaScript candidates run in a fresh Node vm context with a hard timeout and
without passing host objects, require, process, filesystem or network handles.
"""
from __future__ import annotations

import argparse
import ast
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from .inference import generate_text, load_owned_model
from .benchmark import _BalancedHTMLParser, _validate_css

_SAFE_BUILTINS = {
    "min": min, "max": max, "sum": sum, "len": len, "abs": abs,
    "round": round, "str": str, "int": int, "float": float, "bool": bool,
}
_ALLOWED_NODES = (
    ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Call,
    ast.Name, ast.Load, ast.Constant, ast.BinOp, ast.UnaryOp, ast.Compare,
    ast.BoolOp, ast.IfExp, ast.If, ast.Assign, ast.Store, ast.List, ast.Tuple,
    ast.Dict, ast.Subscript, ast.Slice, ast.Add, ast.Sub, ast.USub, ast.UAdd, ast.Not, ast.And,
    ast.Or, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In,
    ast.NotIn,
)


def _strip_fence(source: str) -> str:
    value = source.strip()
    if value.startswith("```"):
        lines = value.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        value = "\n".join(lines).strip()
    return value


def execute_python(source: str, function: str, cases: list[dict]) -> list[object]:
    tree = ast.parse(_strip_fence(source), mode="exec")
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError("Python output must contain exactly one top-level function.")
    definition = tree.body[0]
    if definition.name != function or definition.decorator_list or definition.args.defaults:
        raise ValueError("Python function name, decorators or defaults are not allowed.")
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_NODES):
            raise ValueError(f"Disallowed Python syntax: {type(node).__name__}")
        if isinstance(node, ast.Call) and (
            not isinstance(node.func, ast.Name) or node.func.id not in _SAFE_BUILTINS
        ):
            raise ValueError("Only approved built-in function calls are allowed.")
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            if node.id not in _SAFE_BUILTINS and node.id != function and node.id not in {
                arg.arg for arg in definition.args.args
            }:
                raise ValueError(f"Unknown or unsafe Python name: {node.id}")
    namespace = {"__builtins__": _SAFE_BUILTINS}
    exec(compile(tree, "<semantic-benchmark>", "exec"), namespace, namespace)
    target = namespace[function]
    return [target(*case["input"]) for case in cases]


def execute_javascript(source: str, function: str, cases: list[dict]) -> list[object]:
    node = shutil.which("node")
    if not node:
        raise RuntimeError("Node.js is required for JavaScript semantic tests.")
    if not function.isidentifier():
        raise ValueError("Invalid JavaScript function identifier.")
    with tempfile.TemporaryDirectory(prefix="owned-semantic-js-") as folder:
        candidate = Path(folder) / "candidate.js"
        candidate.write_text(_strip_fence(source), encoding="utf-8")
        runner = r"""
const fs = require('fs');
const vm = require('vm');
const candidate = fs.readFileSync(process.argv[1], 'utf8');
const spec = JSON.parse(process.argv[2]);
const context = Object.create(null);
const args = JSON.stringify(spec.inputs);
const invocation = '\n;globalThis.__semanticResult = JSON.stringify(' +
  args + '.map(values => ' + spec.function + '(...values)));';
vm.runInNewContext(candidate + invocation, context, {
  timeout: 1000,
  codeGeneration: { strings: false, wasm: false }
});
process.stdout.write(context.__semanticResult || 'null');
"""
        spec = {"function": function, "inputs": [case["input"] for case in cases]}
        result = subprocess.run(
            [node, "-e", runner, str(candidate), json.dumps(spec)],
            capture_output=True, text=True, timeout=3, check=False,
            cwd=folder, env={"PATH": str(Path(node).parent)},
        )
        if result.returncode:
            raise ValueError((result.stderr or result.stdout)[-1000:])
        values = json.loads(result.stdout)
        if not isinstance(values, list) or len(values) != len(cases):
            raise ValueError("JavaScript runner returned an invalid result list.")
        return values


def score_task(task: dict, completion: str) -> dict:
    language = task["language"]
    try:
        if language == "python":
            actual = execute_python(completion, task["function"], task["cases"])
        elif language == "javascript":
            actual = execute_javascript(completion, task["function"], task["cases"])
        elif language == "html":
            _BalancedHTMLParser().finish(_strip_fence(completion))
            actual = [True]
        elif language == "css":
            _validate_css(_strip_fence(completion))
            actual = [True]
        else:
            raise ValueError(f"Unsupported semantic benchmark language: {language}")
        expected = task["expected"]
        markers = task.get("expected_contains", [])
        markers_ok = all(marker in _strip_fence(completion) for marker in markers)
        passed = actual == expected and markers_ok
        return {"passed": passed, "actual": actual, "expected": expected,
                "expected_markers_passed": markers_ok, "error": None}
    except Exception as exc:
        return {"passed": False, "actual": None, "expected": task["expected"],
                "error": f"{type(exc).__name__}: {exc}"}


def run_benchmark(model_dir: Path, tasks_path: Path, *, device: str = "cpu",
                  max_new_tokens: int = 128) -> dict:
    model, tokenizer, manifest = load_owned_model(model_dir, device=device)
    tasks = [json.loads(line) for line in tasks_path.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    results = []
    for index, task in enumerate(tasks, 1):
        output = generate_text(model, tokenizer, task["prompt"], max_new_tokens=max_new_tokens,
                               temperature=1.0, top_k=1, do_sample=False)
        completion = output[len(task["prompt"]):] if output.startswith(task["prompt"]) else output
        results.append({
            "task": index, "language": task["language"],
            "completion_preview": completion[-500:],
            **score_task(task, completion),
        })
    passed = sum(row["passed"] for row in results)
    return {
        "checkpoint_sha256": manifest.get("checkpoint", {}).get("sha256"),
        "task_count": len(results), "passed": passed, "failed": len(results) - passed,
        "pass_rate": passed / len(results) if results else 0.0,
        "results": results,
        "acceptance_note": "Execution-backed tests validate these fixed examples only; they do not establish general coding competence.",
        "execution_policy": "Restricted Python AST and safe builtins; Node vm diagnostic context with timeout (not a hostile-code security boundary); HTML/CSS structural validation.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--tasks", required=True, type=Path)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--max-new-tokens", type=int, default=128)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run_benchmark(args.model_dir, args.tasks, device=args.device,
                           max_new_tokens=args.max_new_tokens)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] == report["task_count"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
