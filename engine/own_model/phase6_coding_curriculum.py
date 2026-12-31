"""Create provenance-labelled Phase 6 coding SFT examples authored for this repository."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

SOURCE = "MY OWN VIP AI Code Studio original Phase 6 coding curriculum"
LICENSE = "Project-original synthetic educational examples; authorized for this repository"
DOMAINS = (
    "catalog", "booking", "ledger", "reading_list", "meal_plan", "study_tracker",
    "device_registry", "issue_tracker", "asset_registry", "event_schedule",
    "course_tracker", "bookmark_manager",
)


def _record(prompt: str, answer: str, kind: str) -> dict:
    return {
        "prompt": prompt,
        "text": prompt + answer,
        "source": SOURCE,
        "license": LICENSE,
        "scale_eligible": False,
        "language": "programming-code",
        "locale": "code",
        "category": f"phase6-{kind}",
    }


def records() -> list[dict]:
    result: list[dict] = []
    for domain in DOMAINS:
        for variant in range(4):
            store = f"{domain}_{variant}_store.py"
            report = f"{domain}_{variant}_report.py"
            add_name = f"add_{domain}_record_{variant}"
            get_name = f"get_{domain}_record_{variant}"
            count_name = f"count_{domain}_records_{variant}"
            store_source = (
                "_records = {}\n\n"
                f"def {add_name}(record_id, value):\n"
                "    if not isinstance(record_id, str) or not record_id.strip():\n"
                "        raise ValueError('record_id must be non-empty')\n"
                "    _records[record_id] = value\n"
                "    return value\n\n"
                f"def {get_name}(record_id):\n"
                "    return _records.get(record_id)\n"
            )
            report_source = (
                f"from {domain}_{variant}_store import _records\n\n"
                f"def {count_name}():\n"
                "    return len(_records)\n"
            )
            payload = {"files": [{"path": store, "content": store_source},
                                 {"path": report, "content": report_source}]}
            prompt = (
                f"Create a two-file Python {domain.replace('_', ' ')} project, variation {variant + 1}. "
                "Return only one JSON object with a files array; each file has path and content. "
                "Use related modules and valid Python imports.\n"
            )
            result.append(_record(prompt, json.dumps(payload, ensure_ascii=False, separators=(",", ":")), "multi-file"))
    
            broken = (
                f"def calculate_{domain}_total_{variant}(values):\n"
                "    total = 0\n"
                "    for value in values:\n"
                "        total -= value  # deliberate defect\n"
                "    return total\n"
            )
            fixed = broken.replace("total -= value  # deliberate defect", "total += value")
            prompt = (
                "Repair the deliberate logic defect in this Python function. "
                "Return only the complete corrected Python source; preserve its public function name.\n"
                + broken
            )
            result.append(_record(prompt, fixed, "debugging"))
    
            prefix = (
                f"def normalize_{domain}_key_{variant}(value):\n"
                "    if not isinstance(value, str):\n"
                "        raise TypeError('value must be text')\n"
                "    return value.strip().casefold()\n\n"
            )
            continuation = (
                f"def find_{domain}_records_{variant}(records, query):\n"
                "    normalized = str(query).strip().casefold()\n"
                "    matches = []\n"
                "    for record in records:\n"
                "        if normalized in str(record).casefold():\n"
                "            matches.append(record)\n"
                "    return matches\n"
            )
            prompt = (
                "Continue this Python module with one new, complete, useful function. "
                "Do not repeat the existing function. Return Python source only.\n"
                + prefix
            )
            result.append(_record(prompt, continuation, "continuation"))
    
    unique = {}
    for item in result:
        digest = hashlib.sha256(item["text"].encode("utf-8")).hexdigest()
        unique[digest] = item
    return [unique[key] for key in sorted(unique)]


def write_records(output: Path) -> dict:
    rows = records()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    return {
        "status": "ok",
        "total": len(rows),
        "categories": {name: sum(row["category"] == f"phase6-{name}" for row in rows)
                       for name in ("multi-file", "debugging", "continuation")},
        "source": SOURCE,
        "license": LICENSE,
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "held_out_acceptance_tasks_included": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    report = write_records(args.output)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
