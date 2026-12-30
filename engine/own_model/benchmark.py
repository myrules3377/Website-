"""Held-out multilingual, reasoning and code diagnostics; generated code is parsed, never executed."""
from __future__ import annotations
import argparse
import ast
import json
import shutil
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path


def score_output(language: str, output: str, expected_contains: list[str] | None = None,
                 *, generated_text: str | None = None) -> dict:
    expected = expected_contains or []
    # Markers must occur in the completion, never merely in the supplied prompt.
    marker_source = output if generated_text is None else generated_text
    markers_ok = all(marker in marker_source for marker in expected)
    syntax_status = "not_applicable"
    syntax_error = None
    normalized = language.lower()
    if normalized == "python":
        try:
            ast.parse(output)
            syntax_status = "passed"
        except SyntaxError as exc:
            syntax_status, syntax_error = "failed", f"line {exc.lineno}: {exc.msg}"
    elif normalized == "json":
        try:
            json.loads(output)
            syntax_status = "passed"
        except json.JSONDecodeError as exc:
            syntax_status, syntax_error = "failed", f"line {exc.lineno}, column {exc.colno}"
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
        "passed": passed, "expected_markers_passed": markers_ok,
        "syntax_status": syntax_status, "syntax_error": syntax_error, "executed": False,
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
        language, locale = item.get("language", "text"), item.get("locale", "unspecified")
        category, markers = item.get("category", "coding"), item.get("expected_contains", [])
        if not all(isinstance(x, str) and x.strip() for x in (language, locale, category)):
            raise ValueError(f"Line {line_number} has invalid language, locale or category.")
        if not isinstance(markers, list) or not all(isinstance(x, str) for x in markers):
            raise ValueError(f"Line {line_number} has invalid expected_contains.")
        tasks.append({
            "prompt": item["prompt"], "language": language, "locale": locale,
            "category": category, "expected_contains": markers,
        })
    if not tasks:
        raise ValueError("Benchmark dataset contains no tasks.")
    return tasks


def run_benchmark(model_dir: Path, tasks_path: Path, *, device: str = "cpu", max_new_tokens: int = 128) -> dict:
    from .inference import generate_text, load_owned_model
    model, tokenizer, manifest = load_owned_model(model_dir, device=device)
    tasks = load_tasks(tasks_path)
    results = []
    category_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "failed": 0})
    locale_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"passed": 0, "failed": 0})
    for index, task in enumerate(tasks, 1):
        output = generate_text(model, tokenizer, task["prompt"], max_new_tokens=max_new_tokens,
                               temperature=0.1, top_k=1)
        completion = output[len(task["prompt"]):] if output.startswith(task["prompt"]) else output
        score = score_output(task["language"], output, task["expected_contains"],
                             generated_text=completion)
        status = "passed" if score["passed"] else "failed"
        category_counts[task["category"]][status] += 1
        locale_counts[task["locale"]][status] += 1
        results.append({
            "task": index, "language": task["language"], "locale": task["locale"],
            "category": task["category"], "output_preview": output[-500:],
            "completion_preview": completion[-500:], **score,
        })
    passed = sum(item["passed"] for item in results)
    return {
        "model_name": manifest.get("model_name", "MY OWN Coding Model"),
        "checkpoint_sha256": manifest.get("checkpoint", {}).get("sha256"),
        "task_count": len(results), "passed": passed, "failed": len(results) - passed,
        "pass_rate": passed / len(results),
        "by_category": dict(sorted(category_counts.items())),
        "by_locale": dict(sorted(locale_counts.items())),
        "results": results,
        "acceptance_note": (
            "Marker matching and syntax checks are diagnostics, not proof of semantic reasoning, "
            "language understanding or professional coding ability. Use independently authored, "
            "representative held-out tasks and human review."
        ),
        "executed_generated_code": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate an owned model on held-out multilingual, reasoning and code tasks.")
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
