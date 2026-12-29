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
from collections import Counter, defaultdict
from pathlib import Path

SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\\bAKIA[0-9A-Z]{16}\\b"),
    re.compile(r"\\bgh[pousr]_[A-Za-z0-9]{20,}\\b"),
    re.compile(r"\\bsk-[A-Za-z0-9_-]{24,}\\b"),
    re.compile(r"(?i)(?:api[_-]?key|access[_-]?token|secret)\\s*[:=]\\s*['\\"][^'\\"]{12,}['\\"]"),
]


def _normalize(text: str) -> str:
    return " ".join(text.split()).casefold()


def _category(text: str) -> str:
    match = re.search(r"(?m)^Category:\\s*([^\\r\\n]+)", text)
    return match.group(1).strip().casefold() if match else "uncategorized"


def prepare_records(records: list[dict]) -> tuple[dict[str, list[dict]], dict]:
    splits = {"train": [], "validation": [], "test": []}
    seen: set[str] = set()
    report = {
        "accepted": 0,
        "duplicates": 0,
        "rejected": 0,
        "secret_flagged": 0,
        "split_counts": {},
        "category_counts": {},
        "category_split_counts": {},
        "license_counts": {},
        "source_counts": {},
        "warnings": [],
    }
    categories: Counter[str] = Counter()
    category_splits: dict[str, Counter[str]] = defaultdict(Counter)
    licenses: Counter[str] = Counter()
    sources: Counter[str] = Counter()
    for item in records:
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
        category = _category(text)
        clean_source = source.strip()[:300]
        clean_license = license_name.strip()[:100]
        splits[split].append({
            "text": text.strip(),
            "source": clean_source,
            "license": clean_license,
            "content_sha256": digest,
            "category": category,
        })
        report["accepted"] += 1
        categories[category] += 1
        category_splits[category][split] += 1
        licenses[clean_license] += 1
        sources[clean_source] += 1
    report["split_counts"] = {key: len(value) for key, value in splits.items()}
    report["category_counts"] = dict(sorted(categories.items()))
    report["category_split_counts"] = {
        category: {split: counts.get(split, 0) for split in splits}
        for category, counts in sorted(category_splits.items())
    }
    report["license_counts"] = dict(sorted(licenses.items()))
    report["source_counts"] = dict(sorted(sources.items()))
    if report["accepted"] == 0:
        report["warnings"].append("No usable records were accepted.")
    if any(count == 0 for count in report["split_counts"].values()):
        report["warnings"].append("At least one split is empty; add more unique records before training/evaluation.")
    if report["rejected"]:
        report["warnings"].append("Rejected records require review before training.")
    report["policy_note"] = "Source and licence metadata are user-supplied and are not independent proof of licence or ownership."
    report["quality_note"] = "Review per-category split coverage and provenance; tiny corpora may not populate every split."
    return splits, report


def prepare_file(input_path: Path, output_dir: Path) -> dict:
    raw = input_path.read_bytes()
    records = []
    for line_number, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_number}") from exc
    splits, report = prepare_records(records)
    report["input_sha256"] = hashlib.sha256(raw).hexdigest()
    report["input_records"] = len(records)
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, items in splits.items():
        (output_dir / f"{name}.jsonl").write_text(
            "".join(json.dumps(item, ensure_ascii=False) + "\\n" for item in items),
            encoding="utf-8",
        )
    (output_dir / "dataset-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate provenance fields, deduplicate, scan secrets and audit/split a JSONL coding dataset.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = prepare_file(args.input, args.output)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
