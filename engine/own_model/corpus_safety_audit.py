"""Fail-closed privacy, secret, and split-leakage checks for JSONL corpora.

This is a screening tool, not a legal opinion or proof that no personal data
exists. It reports counts and file/line references only, never matched values.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

_SECRET_PATTERNS = {
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "github_token": re.compile(r"\\bgh[pousr]_[A-Za-z0-9_]{20,}\\b"),
    "openai_key": re.compile(r"\\bsk-[A-Za-z0-9_-]{24,}\\b"),
    "aws_access_key": re.compile(r"\\bAKIA[0-9A-Z]{16}\\b"),
    "generic_assignment": re.compile(
        r"(?i)\\b(?:api[_-]?key|secret|password|access[_-]?token)\\s*[:=]\\s*['\\"]?[A-Za-z0-9_./+=-]{16,}"
    ),
}
_PII_PATTERNS = {
    "email": re.compile(r"\\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}\\b"),
    "phone_like": re.compile(r"(?<!\\w)(?:\\+?\\d[\\d .()-]{7,}\\d)(?!\\w)"),
}


def _walk_jsonl(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.jsonl") if p.is_file())


def audit_corpus_safety(model_root: Path) -> dict[str, Any]:
    split_hashes: dict[str, dict[str, str]] = defaultdict(dict)
    findings: Counter[str] = Counter()
    parse_errors: list[str] = []
    row_count = 0
    split_rows: Counter[str] = Counter()
    unassigned_split_rows = 0
    file_count = 0

    for folder in ("curriculum", "benchmarks"):
        for path in _walk_jsonl(model_root / folder):
            file_count += 1
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeError):
                parse_errors.append(f"{path}: unreadable text file")
                continue
            for line_no, raw in enumerate(lines, 1):
                if not raw.strip():
                    continue
                row_count += 1
                try:
                    row = json.loads(raw)
                except json.JSONDecodeError:
                    parse_errors.append(f"{path}:{line_no}: invalid JSON")
                    continue
                if not isinstance(row, dict):
                    parse_errors.append(f"{path}:{line_no}: row is not an object")
                    continue
                serialized = json.dumps(row, ensure_ascii=False, sort_keys=True)
                for name, pattern in _SECRET_PATTERNS.items():
                    if pattern.search(serialized):
                        findings[f"secret:{name}"] += 1
                for name, pattern in _PII_PATTERNS.items():
                    if pattern.search(serialized):
                        findings[f"pii_candidate:{name}"] += 1

                split = row.get("split") or row.get("partition") or row.get("subset")
                text_value = row.get("prompt") or row.get("text") or row.get("content")
                if isinstance(split, str) and split.strip() and isinstance(text_value, str) and text_value.strip():
                    split_name = split.strip().casefold()
                    split_rows[split_name] += 1
                    digest = hashlib.sha256(text_value.strip().casefold().encode("utf-8")).hexdigest()
                    split_hashes[digest].setdefault(split_name, f"{path}:{line_no}")
                else:
                    unassigned_split_rows += 1

    cross_split = [
        {"digest_prefix": digest[:12], "splits": sorted(locations)}
        for digest, locations in split_hashes.items() if len(locations) > 1
    ]
    split_names = set(split_rows)
    return {
        "schema_version": "1.0.0",
        "files_scanned": file_count,
        "records_scanned": row_count,
        "parse_errors": parse_errors,
        "privacy_secret_findings": dict(sorted(findings.items())),
        "split_record_counts": dict(sorted(split_rows.items())),
        "records_without_explicit_split_metadata": unassigned_split_rows,
        "cross_split_exact_text_duplicates": cross_split,
        "gates": {
            "jsonl_parse": "PASS" if not parse_errors else "FAIL",
            "secret_scan": "PASS" if not any(k.startswith("secret:") for k in findings) else "REVIEW_REQUIRED",
            "pii_screen": "PASS" if not any(k.startswith("pii_candidate:") for k in findings) else "REVIEW_REQUIRED",
            "split_metadata": "PASS" if split_names and unassigned_split_rows == 0 else "PENDING",
            "cross_split_exact_duplicates": "PASS" if not cross_split else "FAIL",
            "human_privacy_review": "USER_ATTESTED_SEPARATELY",
            "training_eligible": "BLOCKED",
        },
        "limitations": [
            "Regex screening cannot prove absence of personal data or secrets.",
            "Exact text hashes do not detect semantic or near-duplicate leakage.",
            "Missing split metadata prevents a complete train/validation/test leakage conclusion.",
            "A clean scan does not replace human privacy review or source-specific provenance review.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit privacy, secrets, and split leakage in curriculum JSONL.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = audit_corpus_safety(args.root)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 1 if report["parse_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
