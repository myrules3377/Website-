"""Prepare a licence/provenance-aware coding corpus into deterministic splits.

Input JSONL records require: text, source, and license.
This tool does not download data or certify that a claimed licence is true.
Only process data you created or are authorised to reuse.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b"),
    re.compile(r"(?i)(?:api[_-]?key|access[_-]?token|secret)\s*[:=]\s*['\"][^'\"]{12,}['\"]"),
]

def _normalize(text: str) -> str:
    return " ".join(text.split()).casefold()

def prepare_records(records: list[dict]) -> tuple[dict[str, list[dict]], dict]:
    splits = {"train": [], "validation": [], "test": []}
    seen: set[str] = set()
    report = {"accepted": 0, "duplicates": 0, "rejected": 0, "secret_flagged": 0, "split_counts": {}}
    for number, item in enumerate(records, 1):
        if not isinstance(item, dict):
            report["rejected"] += 1
            continue
        text = item.get("text")
        source = item.get("source")
        license_name = item.get("license")
        if not all(isinstance(value, str) and value.strip() for value in (text, source, license_name)):
            report["rejected"] += 1
            continue
        if len(text.encode("utf-8")) > 100_000:
            report["rejected"] += 1
            continue
        if any(pattern.search(text) for pattern in SECRET_PATTERNS):
            report["secret_flagged"] += 1
            report["rejected"] += 1
            continue
        digest = hashlib.sha256(_normalize(text).encode("utf-8")).hexdigest()
        if digest in seen:
            report["duplicates"] += 1
            continue
        seen.add(digest)
        bucket = int(digest[:8], 16) % 100
        split = "train" if bucket < 80 else "validation" if bucket < 90 else "test"
        splits[split].append({
            "text": text.strip(),
            "source": source.strip()[:300],
            "license": license_name.strip()[:100],
            "content_sha256": digest,
        })
        report["accepted"] += 1
    report["split_counts"] = {key: len(value) for key, value in splits.items()}
    report["policy_note"] = "Metadata is user-supplied and is not independent proof of licence or ownership."
    report["quality_note"] = "Review provenance and split sizes before training; tiny corpora may not populate all splits."
    return splits, report

def prepare_file(input_path: Path, output_dir: Path) -> dict:
    records = []
    for line_number, line in enumerate(input_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_number}") from exc
    splits, report = prepare_records(records)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, items in splits.items():
        (output_dir / f"{name}.jsonl").write_text(
            "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in items),
            encoding="utf-8",
        )
    (output_dir / "dataset-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return report

def main() -> int:
    parser = argparse.ArgumentParser(description="Validate provenance fields, deduplicate, scan secrets and split a JSONL coding dataset.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = prepare_file(args.input, args.output)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
