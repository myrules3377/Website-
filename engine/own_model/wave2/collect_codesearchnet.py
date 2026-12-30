"""Collect a reproducible 100k MIT-only CodeSearchNet bootstrap corpus.

This creates a candidate corpus, NOT legal or human-review approval. The source card
states MIT-only selection and per-repository GitHub licence checks, while also
documenting residual limitations. Records remain blocked from the strict Wave 2
training gate until human rights/privacy review is completed.
"""
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path

DATASET = "PiotrSty/code-search-net-mit"
REVISION = "e7b0533"
SOURCE_ID = "codesearchnet-mit"
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
    re.compile(r"(?i)(?:password|api[_-]?key|access[_-]?token|secret)\s*[:=]\s*\S{12,}"),
]
EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)

def normalize(row: dict, split: str) -> dict | None:
    text = row.get("text") or ""
    url = row.get("url") or ""
    license_url = row.get("license_source") or ""
    repo = row.get("repo") or ""
    license_name = str(row.get("license") or "").upper()
    if not text.strip() or not url.startswith("https://") or not license_url.startswith("https://"):
        return None
    if license_name != "MIT" or row.get("license_class") != "permissive":
        return None
    if EMAIL.search(text) or any(p.search(text) for p in SECRET_PATTERNS):
        return None
    match = re.search(r"/blob/([0-9a-f]{7,40})/", url)
    if not match:
        return None
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return {
        "source_id": SOURCE_ID,
        "source_url": url,
        "revision": match.group(1),
        "license": "MIT",
        "attribution": repo,
        "text": text,
        "content_sha256": digest,
        "rights_evidence_url": license_url,
        "rights_review": {
            "status": "pending_manual_review",
            "review_reference": "upstream-dataset-card-and-per-repository-license-metadata",
            "reviewed_at": None
        },
        "safety": {
            "secrets_scrubbed": True,
            "pii_screened_automatically": True,
            "pii_reviewed": False
        },
        "dataset": DATASET,
        "dataset_revision": REVISION,
        "original_split": split,
        "language": row.get("language", "unknown"),
        "upstream_record_id": row.get("id", "")
    }

def balanced_language_targets(total: int) -> dict[str, int]:
    languages = ("python", "go", "java", "ruby")
    base, remainder = divmod(total, len(languages))
    return {lang: base + (index < remainder) for index, lang in enumerate(languages)}

def collect(output: Path, train_target: int = 100000, validation_target: int = 10000, test_target: int = 10000):
    """Collect balanced, source-split-preserving candidate records across four languages.

    The upstream parquet is ordered in a way that can place only Go/Java in the
    first 100k train rows. Scan the full stream until per-language quotas are met;
    never stop just because the aggregate split count has been reached.
    """
    output.mkdir(parents=True, exist_ok=True)
    targets = {"train": train_target, "validation": validation_target, "test": test_target}
    languages = ("python", "go", "java", "ruby")
    language_targets = {split: balanced_language_targets(total) for split, total in targets.items()}
    rows = {name: [] for name in targets}
    counts = {name: {lang: 0 for lang in languages} for name in targets}
    global_seen = set()
    dropped = 0
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise RuntimeError("Install the pinned collection dependency: pip install datasets==3.3.2 pyarrow==19.0.1") from exc
    ds = load_dataset(DATASET, split="train", revision=REVISION, streaming=True)
    for raw in ds:
        split = raw.get("split")
        language = str(raw.get("language") or "unknown").lower()
        if split not in targets or language not in languages:
            continue
        if counts[split][language] >= language_targets[split][language]:
            continue
        record = normalize(raw, split)
        if record is None or record["content_sha256"] in global_seen:
            dropped += 1
            continue
        global_seen.add(record["content_sha256"])
        rows[split].append(record)
        counts[split][language] += 1
        if all(
            counts[s][lang] >= language_targets[s][lang]
            for s in targets for lang in languages
        ):
            break
    report = {
        "dataset": DATASET, "revision": REVISION,
        "targets": targets,
        "language_targets": language_targets,
        "collected": {k: len(v) for k, v in rows.items()},
        "collected_by_language": counts,
        "total_collected": sum(map(len, rows.values())),
        "dropped": dropped,
        "collection_complete": all(
            counts[s][lang] == language_targets[s][lang]
            for s in targets for lang in languages
        ),
        "training_approval": "BLOCKED_PENDING_HUMAN_RIGHTS_AND_PRIVACY_REVIEW",
        "limitations": [
            "The upstream dataset card reports four languages: Python, Go, Java and Ruby.",
            "Upstream card reports MIT-only selection and per-repository licence API checks.",
            "Upstream card also reports that licence detection may be imperfect and vendored/generated files were not fully checked.",
            "Automated email/secret screening is not a substitute for full privacy review.",
            "Preserve upstream copyright and MIT permission notices before redistribution or training."
        ]
    }
    for split, items in rows.items():
        path = output / f"{split}.jsonl"
        path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\\n" for x in items), encoding="utf-8")
    (output / "collection-report.json").write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")
    return report

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--train", type=int, default=100000)
    p.add_argument("--validation", type=int, default=10000)
    p.add_argument("--test", type=int, default=10000)
    a = p.parse_args()
    report = collect(a.output, a.train, a.validation, a.test)
    print(json.dumps(report, indent=2))
    return 0 if report["collection_complete"] else 2

if __name__ == "__main__":
    raise SystemExit(main())
