#!/usr/bin/env python3
"""Phase 6 safe project validator: syntax, local references, hashes and line metrics.

This validator never executes generated project code. JavaScript is syntax-checked
with Node and Python parsers; local HTML asset references are checked.
"""
from __future__ import annotations
import argparse, ast, hashlib, json, re, subprocess
from pathlib import Path, PurePosixPath

COMMENT = re.compile(r"^\s*(?://|#|/\*|\*|\*/|<!--|-->)")
DELIMITER = re.compile(r"^[{}()\[\];,]+$")

def substantive_lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines()
            if line.strip() and not COMMENT.match(line) and not DELIMITER.match(line.strip())]

def safe_path(value: str) -> bool:
    p = PurePosixPath(value)
    return bool(value) and not p.is_absolute() and all(x not in ("", ".", "..") for x in p.parts) and "\\" not in value

def validate(root: Path) -> dict:
    requested_root = Path(root)
    if requested_root.is_symlink():
        raise ValueError("project root must not be a symbolic link")
    root = requested_root.resolve(strict=True)
    errors, warnings, files, all_lines = [], [], [], []
    if not root.is_dir():
        raise ValueError("project root must be a directory")
    for path in sorted(root.rglob("*")):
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
        raw = path.read_bytes()
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError:
            errors.append({"file": rel, "message": "file is not UTF-8"})
            continue
        lines = substantive_lines(content)
        all_lines.extend(lines)
        item = {"path": rel, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                "substantive_lines": len(lines)}
        files.append(item)
        if path.suffix == ".py":
            try: ast.parse(content, filename=rel)
            except SyntaxError as exc: errors.append({"file": rel, "message": f"Python syntax: {exc}"})
        elif path.suffix in (".js", ".mjs", ".cjs"):
            result = subprocess.run(["node", "--check", str(path)], cwd=root,
                                    capture_output=True, text=True, timeout=20)
            if result.returncode:
                errors.append({"file": rel, "message": (result.stderr or result.stdout).strip()[:2000]})
        if path.suffix.lower() in (".html", ".htm"):
            for ref in re.findall(r"""(?:src|href)\s*=\s*["']([^"'#?]+)""", content, re.I):
                if re.match(r"^(?:https?:|data:|mailto:|//)", ref, re.I):
                    continue
                target = (path.parent / ref.split("?", 1)[0]).resolve()
                if root not in target.parents and target != root:
                    errors.append({"file": rel, "message": f"reference escapes project: {ref}"})
                elif not target.is_file():
                    errors.append({"file": rel, "message": f"required local reference not found: {ref}"})
    counts = {}
    for line in all_lines: counts[line] = counts.get(line, 0) + 1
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
