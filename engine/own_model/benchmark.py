"""Held-out multilingual, reasoning and code diagnostics; generated code is parsed, never executed."""
from __future__ import annotations
import argparse
import ast
import json
import re
import shutil
import subprocess
import tempfile
from html.parser import HTMLParser
from collections import defaultdict
from pathlib import Path


def normalize_answer(value: str) -> str:
    value = re.sub(r"\s+", " ", value.strip()).casefold()
    return value.rstrip(" .!?؟۔")


def extract_final_answer(text: str) -> str:
    """Extract the last explicit final-answer line, otherwise the last non-empty line."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in reversed(lines):
        match = re.match(r"^(?:final\s+answer|answer)\s*[:：-]\s*(.+)$", line, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip().strip(chr(96) + chr(39))
    return lines[-1].strip().strip(chr(96) + chr(39)) if lines else str()



class _BalancedHTMLParser(HTMLParser):
    VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
                 "meta", "param", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []

    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID_TAGS:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        return

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1] != tag:
            raise ValueError(f"Unexpected or mismatched closing HTML tag: {tag}")
        self.stack.pop()

    def finish(self, source: str):
        self.feed(source)
        self.close()
        if self.stack:
            raise ValueError(f"Unclosed HTML tag: {self.stack[-1]}")


def _validate_css(source: str) -> None:
    cleaned = re.sub(r"/\*.*?\*/", "", source, flags=re.DOTALL).strip()
    rule_pattern = r"([^{}]+)\{([^{}]*)\}"
    rules = list(re.finditer(rule_pattern, cleaned))
    remainder = re.sub(rule_pattern, "", cleaned).strip()
    if not rules or remainder or cleaned.count("{") != cleaned.count("}"):
        raise ValueError("CSS contains an invalid or unbalanced rule block")
    for rule in rules:
        selector, body = rule.group(1).strip(), rule.group(2).strip()
        if not selector or not body:
            raise ValueError("CSS selector and declaration block must be non-empty")
        declarations = [part.strip() for part in body.split(";") if part.strip()]
        if not declarations:
            raise ValueError("CSS rule has no declarations")
        for declaration in declarations:
            if ":" not in declaration:
                raise ValueError(f"Invalid CSS declaration: {declaration}")
            property_name, value = (part.strip() for part in declaration.split(":", 1))
            if not re.fullmatch(r"--[a-zA-Z0-9_-]+|[a-zA-Z-]+", property_name) or not value:
                raise ValueError(f"Invalid CSS property declaration: {declaration}")


def score_output(language: str, output: str, expected_contains: list[str] | None = None,
                 *, generated_text: str | None = None,
                 expected_answer: str | None = None) -> dict:
    expected = expected_contains or []
    # Markers and exact answers must occur in the completion, never merely in the prompt.
    marker_source = output if generated_text is None else generated_text
    markers_ok = all(marker in marker_source for marker in expected)
    exact_answer_ok = None
    actual_answer = None
    if expected_answer is not None:
        actual_answer = extract_final_answer(marker_source)
        exact_answer_ok = normalize_answer(actual_answer) == normalize_answer(expected_answer)
    syntax_status = "not_applicable"
    syntax_error = None
    normalized = language.lower()
    if normalized == "python":
        try:
            # ast.parse alone accepts duplicate function parameters. compile()
            # performs full compiler syntax validation without executing code.
            compile(output, "<generated-code>", "exec")
            syntax_status = "passed"
        except (SyntaxError, ValueError, TypeError) as exc:
            syntax_status, syntax_error = "failed", str(exc)
    elif normalized == "json":
        try:
            json.loads(output)
            syntax_status = "passed"
        except json.JSONDecodeError as exc:
            syntax_status, syntax_error = "failed", f"line {exc.lineno}, column {exc.colno}"
    elif normalized == "html":
        try:
            _BalancedHTMLParser().finish(output)
            syntax_status = "passed"
        except Exception as exc:
            syntax_status, syntax_error = "failed", str(exc)
    elif normalized == "css":
        try:
            _validate_css(output)
            syntax_status = "passed"
        except ValueError as exc:
            syntax_status, syntax_error = "failed", str(exc)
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
    passed = markers_ok and exact_answer_ok is not False and syntax_status not in {"failed", "skipped"}
    return {
        "passed": passed, "expected_markers_passed": markers_ok,
        "expected_answer_passed": exact_answer_ok, "extracted_answer": actual_answer,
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
        expected_answer = item.get("expected_answer")
        if not all(isinstance(x, str) and x.strip() for x in (language, locale, category)):
            raise ValueError(f"Line {line_number} has invalid language, locale or category.")
        if not isinstance(markers, list) or not all(isinstance(x, str) for x in markers):
            raise ValueError(f"Line {line_number} has invalid expected_contains.")
        if expected_answer is not None and (not isinstance(expected_answer, str) or not expected_answer.strip()):
            raise ValueError(f"Line {line_number} has invalid expected_answer.")
        tasks.append({
            "prompt": item["prompt"], "language": language, "locale": locale,
            "category": category, "expected_contains": markers,
            "expected_answer": expected_answer,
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
                               temperature=1.0, top_k=1, do_sample=False)
        completion = output[len(task["prompt"]):] if output.startswith(task["prompt"]) else output
        score = score_output(task["language"], output, task["expected_contains"],
                             generated_text=completion, expected_answer=task["expected_answer"])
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
        "exact_answer_tasks": sum(task["expected_answer"] is not None for task in tasks),
        "exact_answer_passed": sum(item.get("expected_answer_passed") is True for item in results),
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
