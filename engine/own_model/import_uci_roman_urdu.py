"""Convert official UCI Roman Urdu sentiment CSV/TSV files to provenance-tagged JSONL.

Offline importer: download the source archives yourself, retain the licence and
attribution notices, then run this against the local file. The importer never
fetches files and clearly identifies the narrow sentiment domain.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
import random
import re
from datetime import datetime
from collections import defaultdict
from pathlib import Path

# Mask complete Pakistani mobile and landline patterns before writing public artifacts.
PHONE_RE = re.compile("|".join([
    r"\(?\+\s*92[\s\-)]*\d{2,3}[\s\-)]*\d{3}[\s\-]*\d{3}[\s\-]*\d{2}(?!\d)",
    r"(?<!\d)(?:(?:\+|00)92|0)?3\d{2}[ .\-]?\d{7}(?!\d)",
    r"(?<!\d)0\d{2,4}\s*-\s*\d{6,8}(?:\s*-\s*\d{1,3})?(?!\d)",
    r"(?<!\d)(?:00)?(?:92|0)?3\d{9,}(?!\d)",
]))

EMAIL_RE = re.compile(r"(?i)\\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\\.[A-Z]{2,}\\b")
URL_RE = re.compile(r"(?i)\\b(?:https?://|www\\.)[^\\s<>]+")
SOCIAL_HANDLE_RE = re.compile(r"(?<!\\w)@[A-Za-z0-9_]{2,}")


def _sanitize_review(review: str) -> tuple[str, dict[str, int]]:
    """Mask common contact identifiers before any training artifact is written."""
    redactions: dict[str, int] = {}
    for name, pattern, replacement in (
        ("email", EMAIL_RE, "<EMAIL>"),
        ("url", URL_RE, "<URL>"),
        ("social_handle", SOCIAL_HANDLE_RE, "<HANDLE>"),
        ("phone", PHONE_RE, "<PHONE>"),
    ):
        review, count = pattern.subn(replacement, review)
        if count:
            redactions[name] = count
    return review, redactions



def _normalize_label(label: str, spec: dict) -> str | None:
    return spec["label_map"].get(label.strip().casefold())


DATASETS = {
    "uci-458": {
        "source": "UCI Roman Urdu Data Set (id 458), Zareen Sharf (2017), DOI 10.24432/C58325",
        "url": "https://archive.ics.uci.edu/dataset/458/roman+urdu+data+set",
        "license": "CC-BY-4.0",
        "text_column": 0,
        "label_column": 1,
        "delimiter": ",",
        "label_map": {
            "positive": "positive", "pos": "positive",
            "negative": "negative", "neg": "negative", "neative": "negative",
            "neutral": "neutral",
        },
    },
    "uci-854": {
        "source": "UCI Roman Urdu Sentiment Analysis Dataset (RUSAD, id 854), Mehmood, Essam & Malik (2018), DOI 10.24432/C59046",
        "url": "https://archive.ics.uci.edu/dataset/854/roman+urdu+sentiment+analysis+dataset+(rusad)",
        "license": "CC-BY-4.0",
        "text_column": 1,
        "label_column": 0,
        "delimiter": "\t",
        "label_map": {
            "positive": "positive", "pos": "positive",
            "negative": "negative", "neg": "negative",
        },
    },
}


def _valid_review_timestamp(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _license_review_status(spec: dict) -> str:
    registry_path = Path(__file__).with_name("license_registry.json")
    try:
        sources = json.loads(registry_path.read_text(encoding="utf-8")).get("sources", {})
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return "pending_human_review"
    entry = sources.get(spec["source"])
    if not isinstance(entry, dict):
        return "pending_human_review"
    expected = (
        entry.get("license") == spec["license"]
        and entry.get("source_url") == spec["url"]
        and entry.get("license_evidence_url") == spec["url"]
        and entry.get("attribution") == spec["source"]
        and isinstance(entry.get("reviewed_by"), str) and bool(entry["reviewed_by"].strip())
        and _valid_review_timestamp(entry.get("reviewed_at"))
        and isinstance(entry.get("review_notes"), str) and bool(entry["review_notes"].strip())
    )
    return "approved" if expected and entry.get("review_status") == "approved" else "pending_human_review"


def import_dataset(input_path: Path, output_path: Path, *, dataset: str,
                   text_column: int | None = None, label_column: int | None = None,
                   delimiter: str | None = None, has_header: bool = False,
                   max_per_label: int = 0, seed: int = 42) -> dict:
    if dataset not in DATASETS:
        raise ValueError(f"Unsupported dataset preset: {dataset}")
    if max_per_label < 0:
        raise ValueError("max_per_label must be zero (all) or a positive integer")
    spec = DATASETS[dataset]
    review_status = _license_review_status(spec)
    text_column = spec["text_column"] if text_column is None else text_column
    label_column = spec["label_column"] if label_column is None else label_column
    delimiter = spec["delimiter"] if delimiter is None else delimiter
    if min(text_column, label_column) < 0 or text_column == label_column:
        raise ValueError("Text and label columns must be different non-negative indexes")
    if len(delimiter) != 1:
        raise ValueError("Delimiter must be exactly one character")

    raw = input_path.read_bytes()
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), delimiter=delimiter)
    if has_header:
        next(reader, None)
    grouped: dict[str, list[dict]] = defaultdict(list)
    seen: dict[str, str] = {}
    conflicting_hashes: set[str] = set()
    malformed = duplicate = conflicts = privacy_rejected_unicode = 0
    privacy_redactions: dict[str, int] = defaultdict(int)
    for row in reader:
        if has_header and row is None:
            continue
        if len(row) <= max(text_column, label_column):
            malformed += 1
            continue
        review = row[text_column].strip()
        label_raw = row[label_column].strip()
        label = _normalize_label(label_raw, spec)
        if not review or label is None:
            malformed += 1
            continue
        # Corrupted replacement characters are excluded rather than guessed/repaired.
        if "\\ufffd" in review:
            privacy_rejected_unicode += 1
            continue
        review, redactions = _sanitize_review(review)
        for name, count in redactions.items():
            privacy_redactions[name] += count
        if not review.strip():
            malformed += 1
            continue
        digest = hashlib.sha256(review.encode("utf-8")).hexdigest()
        if digest in seen:
            duplicate += 1
            if seen[digest] != label:
                conflicts += 1
                conflicting_hashes.add(digest)
            continue
        seen[digest] = label
        prompt_text = (
            f"Category: roman-urdu-sentiment-classification-{label}\n"
            "Language: Roman Urdu\n"
            "Task: Classify the sentiment of the following Roman Urdu review. "
            "Use exactly one label: positive, negative, or neutral.\n"
            f"Review: {review}\n"
            "Sentiment:"
        )
        task_text = prompt_text + " " + label
        grouped[label].append({
            "text": task_text,
            "prompt": prompt_text,
            "source": spec["source"],
            "source_url": spec["url"],
            "license_evidence_url": spec["url"],
            "license_review_status": review_status,
            "license": spec["license"],
            "attribution": spec["source"],
            "language": "roman-urdu",
            "category": f"sentiment-classification-{label}",
            "original_record_sha256": digest,
            "label_as_published": label_raw,
        })

    # Remove every copy of a review when the source records disagree on its label.
    if conflicting_hashes:
        for label in list(grouped):
            grouped[label] = [
                record for record in grouped[label]
                if record["original_record_sha256"] not in conflicting_hashes
            ]
    selected = []
    available_by_label = {label: len(rows) for label, rows in sorted(grouped.items())}
    for label, rows in sorted(grouped.items()):
        # Hash-based deterministic sampling keeps each sentiment label balanced.
        rows = sorted(
            rows,
            key=lambda item: hashlib.sha256(
                f"{seed}:{item['original_record_sha256']}".encode("utf-8")
            ).hexdigest(),
        )
        if max_per_label:
            rows = rows[:max_per_label]
        selected.extend(rows)
    selected.sort(key=lambda item: item["original_record_sha256"])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in selected),
        encoding="utf-8",
    )
    label_counts: dict[str, int] = defaultdict(int)
    for item in selected:
        label_counts[item["category"].rsplit("-", 1)[-1]] += 1
    return {
        "dataset": dataset,
        "source": spec["source"],
        "source_url": spec["url"],
        "license": spec["license"],
        "license_evidence_url": spec["url"],
        "license_review_status": review_status,
        "input_file": input_path.name,
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "output_file": output_path.name,
        "accepted": len(selected),
        "malformed": malformed,
        "duplicates": duplicate,
        "conflicting_duplicate_labels": conflicts,
        "privacy_redactions": dict(sorted(privacy_redactions.items())),
        "privacy_rejected_unicode_rows": privacy_rejected_unicode,
        "privacy_status": "automated_contact_redaction_applied_manual_review_still_required",
        "available_by_label": available_by_label,
        "imported_by_label": dict(sorted(label_counts.items())),
        "max_per_label": max_per_label,
        "sampling_seed": seed,
        "text_column": text_column,
        "label_column": label_column,
        "delimiter": delimiter,
        "has_header": has_header,
        "note": "CC BY 4.0 sentiment-domain data only; not general reasoning or coding instruction. Preserve creator attribution and licence.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Import a locally downloaded official UCI Roman Urdu sentiment dataset.")
    parser.add_argument("--dataset", choices=sorted(DATASETS), required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--text-column", type=int)
    parser.add_argument("--label-column", type=int)
    parser.add_argument("--delimiter")
    parser.add_argument("--has-header", action="store_true")
    parser.add_argument("--max-per-label", type=int, default=0,
                        help="Deterministically cap each label (zero imports all).")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = import_dataset(
        args.input, args.output, dataset=args.dataset,
        text_column=args.text_column, label_column=args.label_column,
        delimiter=args.delimiter, has_header=args.has_header,
        max_per_label=args.max_per_label, seed=args.seed,
    )
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
