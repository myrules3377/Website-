"""Merge the two imported UCI Roman Urdu files safely.

Deduplicate on the normalized original review hash across both official sources.
If a review has conflicting labels, discard every copy. If labels agree, keep one
training example and preserve attribution to all source datasets involved.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def merge_files(inputs: list[Path], output: Path) -> dict:
    if len(inputs) < 1:
        raise ValueError("At least one input JSONL is required")
    grouped: dict[str, list[dict]] = defaultdict(list)
    total = 0
    for path in inputs:
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path.name}:{line_number} is not valid JSON") from exc
            digest = record.get("original_record_sha256")
            text = record.get("text")
            category = record.get("category")
            if not all(isinstance(value, str) and value for value in (digest, text, category)):
                raise ValueError(f"{path.name}:{line_number} lacks text, category or original-record fingerprint")
            if record.get("license") != "CC-BY-4.0":
                raise ValueError(f"{path.name}:{line_number} has unexpected licence metadata")
            grouped[digest].append(record)
            total += 1

    accepted = conflicts = same_label_duplicates = 0
    label_counts: Counter[str] = Counter()
    source_counts: Counter[str] = Counter()
    merged = []
    for digest, copies in sorted(grouped.items()):
        labels = {item["category"].rsplit("-", 1)[-1] for item in copies}
        if len(labels) != 1:
            conflicts += len(copies)
            continue
        chosen = dict(copies[0])
        sources = sorted({item["source"] for item in copies if item.get("source")})
        urls = sorted({item["source_url"] for item in copies if item.get("source_url")})
        evidence_urls = sorted({item["license_evidence_url"] for item in copies if item.get("license_evidence_url")})
        chosen["source"] = " | ".join(sources)
        chosen["attribution"] = " | ".join(sorted({
            item.get("attribution", item["source"]) for item in copies
        }))
        chosen["source_url"] = " | ".join(urls)
        chosen["license_evidence_url"] = " | ".join(evidence_urls)
        chosen["license_review_status"] = (
            "approved" if all(item.get("license_review_status") == "approved" for item in copies)
            else "pending_human_review"
        )
        chosen["merged_source_count"] = len(sources)
        merged.append(chosen)
        label = next(iter(labels))
        label_counts[label] += 1
        for source in sources:
            source_counts[source] += 1
        accepted += 1
        same_label_duplicates += len(copies) - 1

    output.parent.mkdir(parents=True, exist_ok=True)
    rendered = "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in merged)
    output.write_text(rendered, encoding="utf-8")
    report = {
        "input_files": [path.name for path in inputs],
        "input_records": total,
        "unique_reviews": len(grouped),
        "accepted": accepted,
        "same_label_duplicates_removed": same_label_duplicates,
        "conflicting_label_records_dropped": conflicts,
        "label_counts": dict(sorted(label_counts.items())),
        "source_counts": dict(sorted(source_counts.items())),
        "license": "CC-BY-4.0",
        "license_review_status": (
            "approved" if merged and all(
                record.get("license_review_status") == "approved" for record in merged
            ) else "pending_human_review"
        ),
        "output_file": output.name,
        "output_sha256": hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
        "note": "Cross-source duplicates removed; reviews with conflicting sentiment labels dropped. Attribution is preserved for every retained source.",
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Merge/deduplicate UCI Roman Urdu sentiment JSONL files.")
    parser.add_argument("--input", action="append", type=Path, required=True,
                        help="Input JSONL; repeat once per source dataset.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    report = merge_files(args.input, args.output)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
