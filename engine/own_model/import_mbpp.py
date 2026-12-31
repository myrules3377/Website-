"""Import the training-only MBPP split with attribution and integrity reporting."""
from __future__ import annotations

import argparse
import ast
import hashlib
from datetime import datetime, timezone
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

DATASET_URL = (
    "https://huggingface.co/datasets/Muennighoff/mbpp/resolve/"
    "d81b8291e5998f5726ab7f35a0a557e761532aac/data/mbpp.jsonl"
)
SOURCE = "Mostly Basic Python Problems (MBPP), Austin et al. (2021), Google Research"
LICENSE = "CC-BY-4.0"
LICENSE_EVIDENCE_URL = "https://huggingface.co/datasets/google-research-datasets/mbpp"


def _valid_review_timestamp(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _license_review_status() -> str:
    registry_path = Path(__file__).with_name("license_registry.json")
    try:
        sources = json.loads(registry_path.read_text(encoding="utf-8")).get("sources", {})
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return "pending_human_review"
    entry = sources.get(SOURCE)
    if not isinstance(entry, dict):
        return "pending_human_review"
    expected = (
        entry.get("license") == LICENSE
        and entry.get("source_url") == DATASET_URL
        and entry.get("license_evidence_url") == LICENSE_EVIDENCE_URL
        and entry.get("attribution") == ATTRIBUTION
        and isinstance(entry.get("reviewed_by"), str) and bool(entry["reviewed_by"].strip())
        and _valid_review_timestamp(entry.get("reviewed_at"))
        and isinstance(entry.get("review_notes"), str) and bool(entry["review_notes"].strip())
    )
    return "approved" if expected and entry.get("review_status") == "approved" else "pending_human_review"


ATTRIBUTION = (
    "Austin et al., Program Synthesis with Large Language Models (2021); "
    "Google Research MBPP; dataset mirror revision d81b8291e5998f5726ab7f35a0a557e761532aac"
)
TRAIN_ID_MIN = 601
TRAIN_ID_MAX = 974
MIN_ACCEPTED = 350
MAX_DOWNLOAD_BYTES = 5 * 1024 * 1024


def convert_rows(rows: list[dict], *, minimum_accepted: int = MIN_ACCEPTED) -> tuple[list[dict], dict]:
    accepted = []
    review_status = _license_review_status()
    skipped = {"outside_official_train_split": 0, "missing_fields": 0, "invalid_python": 0}
    seen_ids = set()
    for row in rows:
        task_id = int(row.get("task_id", -1))
        if not TRAIN_ID_MIN <= task_id <= TRAIN_ID_MAX:
            skipped["outside_official_train_split"] += 1
            continue
        if task_id in seen_ids:
            raise ValueError(f"duplicate MBPP task_id {task_id}")
        seen_ids.add(task_id)
        task = str(row.get("text", "")).strip()
        code = str(row.get("code", "")).strip()
        tests = row.get("test_list") or []
        if not task or not code or not tests:
            skipped["missing_fields"] += 1
            continue
        try:
            ast.parse(code, filename=f"mbpp_{task_id}.py")
        except SyntaxError:
            skipped["invalid_python"] += 1
            continue
        prompt = (
            "Write a Python solution for this programming task. "
            "Return executable Python code that satisfies the supplied training examples.\n"
            f"Task: {task}\n"
            "Training tests:\n"
            + "\n".join(str(test) for test in tests)
            + "\nPython solution:\n"
        )
        accepted.append({
            "prompt": prompt,
            "text": prompt + code,
            "source": SOURCE,
            "source_url": DATASET_URL,
            "license_evidence_url": LICENSE_EVIDENCE_URL,
            "license_review_status": review_status,
            "license": LICENSE,
            "attribution": ATTRIBUTION,
            "source_record_id": f"mbpp-{task_id}",
            "source_revision": "d81b8291e5998f5726ab7f35a0a557e761532aac",
            "language": "programming-code",
            "locale": "en",
            "category": "python-code-generation",
        })
    if len(accepted) < minimum_accepted:
        raise ValueError(
            f"only {len(accepted)} valid official MBPP training records; minimum {minimum_accepted}"
        )
    return accepted, skipped


def download_dataset(url: str = DATASET_URL, *, timeout: int = 25, retries: int = 3) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "MY-OWN-VIP-AI-CODE-STUDIO/Phase6 dataset-import"},
    )
    last_error = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise RuntimeError(f"MBPP download returned HTTP {response.status}")
                payload = response.read(MAX_DOWNLOAD_BYTES + 1)
            if len(payload) > MAX_DOWNLOAD_BYTES:
                raise ValueError("MBPP dataset exceeded the 5 MiB safety limit")
            if not payload:
                raise ValueError("MBPP dataset download was empty")
            return payload
        except (OSError, urllib.error.URLError, TimeoutError, RuntimeError) as exc:
            last_error = exc
            if attempt + 1 < retries:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"MBPP download failed after {retries} attempts: {last_error}")


def import_dataset(output: Path, report_path: Path, *, url: str = DATASET_URL) -> dict:
    payload = download_dataset(url)
    digest = hashlib.sha256(payload).hexdigest()
    rows = []
    for line_number, line in enumerate(payload.decode("utf-8-sig").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid MBPP JSONL at line {line_number}: {exc}") from exc
    records, skipped = convert_rows(rows)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
        encoding="utf-8",
    )
    report = {
        "status": "ok",
        "source": SOURCE,
        "license": LICENSE,
        "license_evidence_url": LICENSE_EVIDENCE_URL,
        "license_review_status": _license_review_status(),
        "attribution": ATTRIBUTION,
        "source_url": url,
        "dataset_card_url": "https://huggingface.co/datasets/google-research-datasets/mbpp",
        "official_repository_url": "https://github.com/google-research/google-research/tree/master/mbpp",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_sha256": digest,
        "source_records": len(rows),
        "imported_training_records": len(records),
        "official_train_task_id_range": [TRAIN_ID_MIN, TRAIN_ID_MAX],
        "official_validation_and_test_splits_imported": False,
        "skipped": skipped,
        "output_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "minimum_accepted_records": MIN_ACCEPTED,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(import_dataset(args.output, args.report), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
