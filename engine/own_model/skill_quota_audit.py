"""Audit per-skill dataset quotas without generating or training data."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path


def _category(row: dict) -> str:
    declared = row.get("category")
    if isinstance(declared, str) and declared.strip():
        return declared.strip()
    text = row.get("text", "")
    match = re.search(r"(?m)^Category:\\s*([^\\r\\n]+)", text)
    return match.group(1).strip() if match else "uncategorized"


def audit_records(records: list[dict], policy: dict) -> dict:
    skills = policy["skills"]
    minimum = int(policy["minimum_records_per_skill"])
    target = int(policy["target_records_per_skill"])
    if minimum < 1 or target < minimum:
        raise ValueError("Invalid per-skill quota policy")

    allowed = {item["id"] for item in skills}
    seen: set[str] = set()
    counts: Counter[str] = Counter()
    rejected = 0
    duplicate = 0

    for row in records:
        if not isinstance(row, dict):
            rejected += 1
            continue
        text = row.get("text")
        source = row.get("source")
        license_name = row.get("license")
        category = _category(row)
        if not all(isinstance(value, str) and value.strip() for value in (text, source, license_name)):
            rejected += 1
            continue
        if license_name != "CC0-1.0" or category not in allowed:
            rejected += 1
            continue
        digest = hashlib.sha256(" ".join(text.split()).casefold().encode("utf-8")).hexdigest()
        if digest in seen:
            duplicate += 1
            continue
        seen.add(digest)
        counts[category] += 1

    skill_report = {}
    for item in skills:
        skill_id = item["id"]
        actual = counts[skill_id]
        skill_report[skill_id] = {
            "group": item["group"],
            "accepted_unique_records": actual,
            "minimum_required": minimum,
            "minimum_deficit": max(0, minimum - actual),
            "target_required": target,
            "target_deficit": max(0, target - actual),
            "minimum_met": actual >= minimum,
        }

    minimum_met_count = sum(value["minimum_met"] for value in skill_report.values())
    total_minimum = minimum * len(skills)
    total_target = target * len(skills)
    return {
        "policy_version": policy["policy_version"],
        "source_policy": policy["source_policy"],
        "skill_count": len(skills),
        "total_minimum_records": total_minimum,
        "total_target_records": total_target,
        "accepted_unique_records": sum(counts.values()),
        "rejected_records": rejected,
        "duplicate_records": duplicate,
        "skills_meeting_minimum": minimum_met_count,
        "skills_below_minimum": len(skills) - minimum_met_count,
        "skill_quotas": skill_report,
        "status": "PASS" if minimum_met_count == len(skills) and rejected == 0 else "BLOCKED",
        "training_enabled": False,
        "model_learning_claim": False,
        "note": "Quota audit only. Counts do not prove semantic quality, language fluency, legal ownership, training, or learned capability."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit per-skill dataset quotas.")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    policy = json.loads(args.policy.read_text(encoding="utf-8"))
    records = []
    for line_number, line in enumerate(args.input.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON on line {line_number}") from exc

    report = audit_records(records, policy)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
