#!/usr/bin/env python3
"""Phase 6 static project validator for syntax, local references, hashes and line metrics.

Generated project code is not executed here. Python, JavaScript, TypeScript and CSS
receive parser checks; HTML, module imports and CSS asset references are inspected.
"""
from __future__ import annotations
import argparse, ast, hashlib, json, keyword, re, subprocess
from pathlib import Path, PurePosixPath

COMMENT = re.compile(r"^\s*(?://|#|/\*|\*|\*/|<!--|-->)")
DELIMITER = re.compile(r"^[{}()\[\];,]+$")
MAX_PROJECT_ENTRIES = 2_000
MAX_PROJECT_FILES = 1_000
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PROJECT_BYTES = 50 * 1024 * 1024
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\\bAKIA[0-9A-Z]{16}\\b"),
    re.compile(r"\\bgh[pousr]_[A-Za-z0-9]{20,}\\b"),
    re.compile(r"\\bsk-[A-Za-z0-9_-]{24,}\\b"),
    re.compile(r"""(?i)(?:api[_-]?key|access[_-]?token|secret)\\s*[:=]\\s*['"][^'"]{12,}['"]"""),
]

def substantive_lines(text: str, language: str = ".py") -> list[str]:
    """Count code-bearing physical lines, applying Python AST rules only to Python."""
    ignored: set[int] = set()
    try:
        tree = ast.parse(text) if language.lower() in {".py", "python"} else None
    except SyntaxError:
        tree = None
    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
                first = node.body[0]
                if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                        and isinstance(first.value.value, str)):
                    ignored.update(range(first.lineno, (first.end_lineno or first.lineno) + 1))
            if isinstance(node, (ast.Pass,)):
                ignored.add(node.lineno)
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and node.value.value is Ellipsis:
                ignored.add(node.lineno)
            elif isinstance(node, ast.Return) and (
                node.value is None or (isinstance(node.value, ast.Constant) and (node.value.value is None or isinstance(node.value.value, bool)))
            ):
                ignored.add(node.lineno)
            elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
                ignored.add(node.lineno)
    result = []
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if number in ignored or not stripped or COMMENT.match(line) or DELIMITER.match(stripped):
            continue
        if stripped in {"pass", "...", "return None", "return True", "return False", "throw new Error('TODO')"}:
            continue
        if re.fullmatch(r"[A-Za-z_$][\w$]*\s*=\s*(?:null|undefined|true|false|[0-9]+|['\"].*['\"])", stripped):
            continue
        result.append(stripped)
    return result


def _line_signature(line: str) -> str:
    value = re.sub(r"(['\"]).*?\1", "STRING", line)
    value = re.sub(r"\b\d+(?:\.\d+)?\b", "NUMBER", value)
    return re.sub(
        r"\b[A-Za-z_$][\w$]*\b",
        lambda match: match.group(0) if keyword.iskeyword(match.group(0)) else "IDENT",
        value,
    )

def safe_path(value: str) -> bool:
    p = PurePosixPath(value)
    return bool(value) and not p.is_absolute() and all(x not in ("", ".", "..") for x in p.parts) and "\\" not in value

def validate(root: Path) -> dict:
    requested_root = Path(root)
    if requested_root.is_symlink():
        raise ValueError("project root must not be a symbolic link")
    root = requested_root.resolve(strict=True)
    errors, warnings, files, all_lines = [], [], [], []
    total_bytes = 0
    entries_seen = 0
    files_seen = 0
    if not root.is_dir():
        raise ValueError("project root must be a directory")
    for path in sorted(root.rglob("*")):
        entries_seen += 1
        if entries_seen > MAX_PROJECT_ENTRIES:
            errors.append({"file": ".", "message": f"project exceeds the {MAX_PROJECT_ENTRIES}-entry safety limit"})
            break
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            errors.append({"file": rel, "message": "symbolic links are not accepted in generated projects"})
            continue
        if path.is_dir():
            continue
        if not path.is_file():
            continue
        resolved = path.resolve()
        if root not in resolved.parents:
            errors.append({"file": rel, "message": "file resolves outside project root"})
            continue
        if not safe_path(rel):
            errors.append({"file": rel, "message": "unsafe path"})
            continue
        files_seen += 1
        if files_seen > MAX_PROJECT_FILES:
            errors.append({"file": rel, "message": f"project exceeds the {MAX_PROJECT_FILES}-file safety limit"})
            break
        try:
            file_size = path.stat().st_size
        except OSError as exc:
            errors.append({"file": rel, "message": f"unable to stat file: {type(exc).__name__}"})
            continue
        if file_size > MAX_FILE_BYTES:
            errors.append({"file": rel, "message": f"file exceeds the {MAX_FILE_BYTES}-byte safety limit"})
            continue
        total_bytes += file_size
        if total_bytes > MAX_PROJECT_BYTES:
            errors.append({"file": rel, "message": f"project exceeds the {MAX_PROJECT_BYTES}-byte total safety limit"})
            break
        try:
            raw = path.read_bytes()
        except OSError as exc:
            errors.append({"file": rel, "message": f"unable to read file: {type(exc).__name__}"})
            continue
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError:
            errors.append({"file": rel, "message": "file is not UTF-8"})
            continue
        if any(pattern.search(content) for pattern in SECRET_PATTERNS):
            errors.append({"file": rel, "message": "credential-like secret detected; rotate it and remove it from the project"})
        lines = substantive_lines(content, path.suffix.lower())
        all_lines.extend(lines)
        item = {"path": rel, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                "substantive_lines": len(lines)}
        files.append(item)
        if path.suffix == ".py":
            try: ast.parse(content, filename=rel)
            except SyntaxError as exc: errors.append({"file": rel, "message": f"Python syntax: {exc}"})
        elif path.suffix.lower() in (".js", ".mjs", ".cjs"):
            result = subprocess.run(["node", "--check", str(path)], cwd=root,
                                    capture_output=True, text=True, timeout=20)
            if result.returncode:
                errors.append({"file": rel, "message": (result.stderr or result.stdout).strip()[:2000]})
        elif path.suffix.lower() in (".ts", ".tsx"):
            repo_root = Path(__file__).resolve().parents[1]
            js = (
                "import ts from 'typescript'; import fs from 'node:fs'; "
                "const file = " + json.dumps(str(path)) + "; "
                "const result = ts.transpileModule(fs.readFileSync(file, 'utf8'), "
                "{reportDiagnostics:true, compilerOptions:{target:ts.ScriptTarget.ES2020, "
                "module:ts.ModuleKind.ESNext, jsx:ts.JsxEmit.ReactJSX}}); "
                "const errors = (result.diagnostics || []).filter(d => d.category === ts.DiagnosticCategory.Error); "
                "if (errors.length) { for (const d of errors) console.error(ts.flattenDiagnosticMessageText(d.messageText, '\\n')); process.exit(1); }"
            )
            result = subprocess.run(["node", "--input-type=module", "-e", js], cwd=repo_root,
                                    capture_output=True, text=True, timeout=30)
            if result.returncode:
                errors.append({"file": rel, "message": (result.stderr or result.stdout).strip()[:2000]})
        elif path.suffix.lower() == ".css":
            repo_root = Path(__file__).resolve().parents[1]
            js = (
                "import postcss from 'postcss'; import fs from 'node:fs'; "
                "const file = " + json.dumps(str(path)) + "; "
                "postcss.parse(fs.readFileSync(file, 'utf8'), {from:file});"
            )
            result = subprocess.run(["node", "--input-type=module", "-e", js], cwd=repo_root,
                                    capture_output=True, text=True, timeout=30)
            if result.returncode:
                errors.append({"file": rel, "message": (result.stderr or result.stdout).strip()[:2000]})

        local_refs = []
        if path.suffix.lower() in (".html", ".htm"):
            local_refs.extend(re.findall(r"""(?:src|href)\s*=\s*["']([^"'#?]+)""", content, re.I))
        elif path.suffix.lower() in (".js", ".mjs", ".cjs", ".ts", ".tsx"):
            local_refs.extend(re.findall(
                r"""(?:\b(?:import|export)\s+(?:[^'"]*?\s+from\s+)?|\brequire\s*\(\s*)['"]([^'"]+)['"]""",
                content,
            ))
            local_refs.extend(re.findall(
                r"""\bimport\s*\(\s*['"]([^'"]+)['"]\s*\)""",
                content,
            ))
            local_refs.extend(re.findall(
                r"""\bnew\s+URL\s*\(\s*['"]([^'"]+)['"]\s*,\s*import\.meta\.url\s*\)""",
                content,
            ))
        elif path.suffix.lower() == ".css":
            local_refs.extend(re.findall(r"""@import\s+(?:url\()?\s*['"]?([^'")\s;]+)""", content, re.I))
            local_refs.extend(re.findall(r"""url\(\s*['"]?([^'")]+)""", content, re.I))
        for ref in local_refs:
            ref = ref.strip()
            if not ref or re.match(r"^(?:https?:|data:|mailto:|tel:|//|#|var\()", ref, re.I):
                continue
            if path.suffix.lower() in (".js", ".mjs", ".cjs", ".ts", ".tsx") and not ref.startswith(("./", "../", "/")):
                # Bare module specifiers (e.g. react, node:fs) are package imports,
                # not project-relative files; dependency validation handles them.
                continue
            target_ref = ref.split("?", 1)[0].split("#", 1)[0]
            target = ((root / target_ref.lstrip("/")) if target_ref.startswith("/")
                      else (path.parent / target_ref)).resolve()
            if root not in target.parents and target != root:
                errors.append({"file": rel, "message": f"reference escapes project: {ref}"})
            elif not target.is_file():
                errors.append({"file": rel, "message": f"required local reference not found: {ref}"})
    counts = {}
    for line in all_lines:
        signature = _line_signature(line)
        counts[signature] = counts.get(signature, 0) + 1
    repeated = sum(n - 1 for n in counts.values() if n > 1)
    total = len(all_lines)
    return {"schema_version": 1, "file_count": len(files), "substantive_lines": total,
            "repeated_line_ratio": (repeated / total) if total else 0,
            "files": files, "errors": errors, "warnings": warnings,
            "passed": bool(files) and not errors}

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--min-lines", type=int, default=0)
    parser.add_argument("--max-repeated-ratio", type=float, default=1.0)
    args = parser.parse_args()
    report = validate(args.project)
    report["passed"] = report["passed"] and report["substantive_lines"] >= args.min_lines and report["repeated_line_ratio"] <= args.max_repeated_ratio
    report["acceptance"] = {"min_substantive_lines": args.min_lines, "max_repeated_line_ratio": args.max_repeated_ratio}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("file_count", "substantive_lines", "repeated_line_ratio", "passed")}))
    return 0 if report["passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
