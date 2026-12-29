"""Held-out code-generation benchmark. Generated source is parsed, never executed."""
from __future__ import annotations

import argparse
import ast
import json
import shutil
import subprocess
import tempfile
from pathlib import Path



def score_output(language: str, output: str, expected_contains: list[str] | None = None) -> dict:
    expected = expected_contains or []
    markers_ok = all(marker in output for marker in expected)
    syntax_status = "not_applicable"
    syntax_error = None
    normalized = language.lower()
    if normalized == "python":
        try:
            ast.parse(output)
            syntax_status = "passed"
        except SyntaxError as exc:
            syntax_status = "failed"
            syntax_error = f"line {exc.lineno}: {exc.msg}"
    elif normalized == "json":
        try:
            json.loads(output)
            syntax_status = "passed"
        except json.JSONDecodeError as exc:
            syntax_status = "failed"
            syntax_error = f"line {exc.lineno}, column {exc.colno}"
    elif normalized in {"javascript", "js"}:
        node = shutil.which("node")
        if node:
            try:
                with tempfile.TemporaryDirectory(prefix="owned-model-benchmark-") as folder:
                    source = Path(folder) / "candidate.js"
                    source.write_text(output, encoding="utf-8")
                    result = subprocess.run(
                        [node, "--check", str(source)], capture_output=True, text=True,
                        timeout=5, check=False, cwd=folder,
                    )
                syntax_status = "passed" if result.returncode == 0 else "failed"
                if result.returncode:
                    syntax_error = (result.stderr or result.stdout)[-800:]
            except subprocess.TimeoutExpired:
                syntax_status, syntax_error = "failed", "Syntax check timed out."
        else:
            syntax_status = "skipped"
    passed = markers_ok and syntax_status not in {"failed", "skipped"}
    return {
        "passed": passed,
        "expected_markers_passed": markers_ok,
        "syntax_status": syntax_status,
        "syntax_error": syntax_error,
        "executed": False,
    }


def load_tasks(path: Path) -> list[dict]:
    tasks = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid task JSON on line {line_number}.") from exc
        if not isinstance(item, dict) or not isinstance(item.get("prompt"), str) or not item["prompt"].strip():
            raise ValueError(f"Line {line_number} needs a non-empty prompt.")
        language = item.get("language", "text")
        markers = item.get("expected_contains", [])
        if not isinstance(language, str) or not isinstance(markers, list) or not all(isinstance(x, str) for x in markers):
            raise ValueError(f"Line {line_number} has invalid language or expected_contains.")
        tasks.append({"prompt": item["prompt"], "language": language, "expected_contains": markers})
    if not tasks:
        raise ValueError("Benchmark dataset contains no tasks.")
    return tasks


def run_benchmark(model_dir: Path, tasks_path: Path, *, device: str = "cpu", max_new_tokens: int = 128) -> dict:
    from .inference import generate_text, load_owned_model
    model, tokenizer, manifest = load_owned_model(model_dir, device=device)
    tasks = load_tasks(tasks_path)
    results = []
    for index, task in enumerate(tasks, 1):
        output = generate_text(
            model, tokenizer, task["prompt"], max_new_tokens=max_new_tokens,
            temperature=0.1, top_k=1,
        )
        score = score_output(task["language"], output, task["expected_contains"])
        results.append({"task": index, "language": task["language"], **score})
    passed = sum(item["passed"] for item in results)
    return {
        "model_name": manifest.get("model_name", "MY OWN Coding Model"),
        "checkpoint_sha256": manifest.get("checkpoint", {}).get("sha256"),
        "task_count": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "pass_rate": passed / len(results),
        "results": results,
        "acceptance_note": "This benchmark is a small diagnostic, not proof of professional coding ability. Review task representativeness and run real project builds separately.",
        "executed_generated_code": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Score an owned-model checkpoint on held-out code-generation tasks.")
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--tasks", required=True, type=Path)
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--max-new-tokens", type=int, default=128)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not 1 <= args.max_new_tokens <= 512:
        parser.error("--max-new-tokens must be between 1 and 512")
    report = run_benchmark(args.model_dir, args.tasks, device=args.device, max_new_tokens=args.max_new_tokens)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
