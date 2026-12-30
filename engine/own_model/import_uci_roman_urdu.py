"""Convert the two official UCI Roman Urdu sentiment datasets into provenance-tagged JSONL.

The importer is offline: download the licensed source files yourself, keep their
licence/attribution notices, then point this script at the local CSV/TSV file.
It does not fetch data, publish raw corpora, or claim that sentiment data teaches
general language understanding.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

DATASETS = {
    "uci-458": {
        "source": "UCI Roman Urdu Data Set (id 458), Zareen Sharf (2017), DOI 10.24432/C58325",
        "url": "https://archive.ics.uci.edu/dataset/458/roman+urdu+data+set",
        "license": "CC-BY-4.0",
        "default_text_column": 0,
        "default_label_column": 1,
        "default_delimiter": ",",
    },
    "uci-854": {
        "source": "UCI Roman Urdu Sentiment Analysis Dataset (RUSAD, id 854), Mehmood, Essam & Malik, DOI 10.24432/C59046",
        "url": "https://archive.ics.uci.edu/dataset/854/roman+urdu+sentiment+analysis+dataset+(rusad)",
        "license": "CC-BY-4.0",
        "default_text_column": 1,
        "default_label_column": 0,
        "default_delimiter": "\t",
    },
}
LABELS = {"positive", "negative", "neutral"}


def import_dataset(input_path: Path, output_path: Path, *, dataset: str,
                   text_column: int | None = None, label_column: int | None = None,
                   delimiter: str | None = None, has_header: bool = False) -> dict:
    if dataset not in DATASETS:
        raise ValueError(f"Unsupported dataset preset: {dataset}")
    spec = DATASETS[dataset]
    text_column = spec["default_text_column"] if text_column is None else text_column
    label_column = spec["default_label_column"] if label_column is None else label_column
    delimiter = spec["default_delimiter"] if delimiter is None else delimiter
    if min(text_column, label_column) < 0 or text_column == label_column:
        raise ValueError("Text and label columns must be different non-negative indexes")
    if len(delimiter) != 1:
        raise ValueError("Delimiter must be exactly one character")

    raw = input_path.read_bytes()
    decoded = raw.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(decoded, newline=""), delimiter=delimiter)
    accepted = rejected = conflicts = 0
    seen: dict[str, str] = {}
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as destination:
        if has_header:
            next(reader, None)
        for row_number, row in enumerate(reader, 2 if has_header else 1):
            required_index = max(text_column, label_column)
            if len(row) <= required_index:
                rejected += 1
                continue
            review = row[text_column].strip()
            label = row[label_column].strip().casefold()
            if not review or label not in LABELS:
                rejected += 1
                continue
            digest = hashlib.sha256(review.encode("utf-8")).hexdigest()
            if digest in seen:
                rejected += 1
                if seen[digest] != label:
                    conflicts += 1
                continue
            seen[digest] = label
            task_text = (
                "Category: roman-urdu-sentiment-classification\n"
                "Language: Roman Urdu\n"
                "Task: Classify the sentiment of the following Roman Urdu review. "
                "Use exactly one label: positive, negative, or neutral.\n"
                f"Review: {review}\n"
                f"Sentiment: {label}"
            )
            record = {
                "text": task_text,
                "source": spec["source"],
                "source_url": spec["url"],
                "license": spec["license"],
                "attribution": spec["source"],
                "language": "roman-urdu",
                "category": "sentiment-classification",
                "original_record_sha256": digest,
            }
            destination.write(json.dumps(record, ensure_ascii=False) + "\n")
            accepted += 1

    return {
        "dataset": dataset,
        "source": spec["source"],
        "source_url": spec["url"],
        "license": spec["license"],
        "input_file": input_path.name,
        "input_sha256": hashlib.sha256(raw).hexdigest(),
        "output_file": output_path.name,
        "accepted": accepted,
        "rejected_or_duplicate": rejected,
        "conflicting_duplicate_labels": conflicts,
        "has_header": has_header,
        "text_column": text_column,
        "label_column": label_column,
        "delimiter": delimiter,
        "note": "Keep original attribution/licence notices. This is sentiment-domain data, not a general reasoning corpus.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Import a locally stored official UCI Roman Urdu sentiment CSV/TSV.")
    parser.add_argument("--dataset", choices=sorted(DATASETS), required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--text-column", type=int)
    parser.add_argument("--label-column", type=int)
    parser.add_argument("--delimiter")
    parser.add_argument("--has-header", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = import_dataset(
        args.input, args.output, dataset=args.dataset,
        text_column=args.text_column, label_column=args.label_column,
        delimiter=args.delimiter, has_header=args.has_header,
    )
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
