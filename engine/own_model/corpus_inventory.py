"""Inventory tracked curricula and independently verified answer packets.

This audit deliberately distinguishes source prompts, answer criteria, weak
expected-token fixtures, and independently verified answer packets. It never
creates gold answers, certifies human review, or approves training.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .answer_verification import verify_record

PACKET_FILES = {
    Path("benchmarks/independent_reasoning_answer_packets.jsonl"),
    Path("benchmarks/comprehensive_skill_answer_packets.jsonl"),
}
CORPUS_DIRS = (Path("curriculum"), Path("benchmarks"))


def _read_jsonl(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append(f"{path}:{line_number}: invalid JSON ({exc.msg})")
            continue
        if not isinstance(value, dict):
            errors.append(f"{path}:{line_number}: row must be a JSON object")
            continue
        rows.append(value)
    return rows, errors


def audit_corpora(project_root: Path) -> dict[str, Any]:
    """Return an evidence-only inventory; training_eligible is always false."""
    model_root = project_root / "engine" / "own_model"
    registry = json.loads(
        (model_root / "ALL_SKILLS_MASTER_REGISTRY.json").read_text(encoding="utf-8")
    )
    skills = sorted(
        item["skill"] for item in registry.get("skill_catalog", [])
        if isinstance(item, dict) and isinstance(item.get("skill"), str)
    )
    attestation_path = model_root / "review_attestation.json"
    attestation = (
        json.loads(attestation_path.read_text(encoding="utf-8"))
        if attestation_path.is_file() else {}
    )
    user_review_attested = attestation.get("status") == "USER_ATTESTED_COMPLETE"
    skill_counts: dict[str, Counter[str]] = defaultdict(Counter)
    file_reports: list[dict[str, Any]] = []
    errors: list[str] = []
    all_rows = 0
    unique_content: set[str] = set()
    duplicate_rows = 0
    packet_verified = Counter()
    packet_statuses = Counter()
    packet_records = 0
    provenance_complete = 0
    provenance_missing_source = 0
    provenance_missing_license = 0
    non_project_source_declarations = 0
    source_declarations: Counter[str] = Counter()
    license_declarations: Counter[str] = Counter()
    corpus_paths = sorted(
        path for folder in CORPUS_DIRS
        for path in (model_root / folder).rglob("*.jsonl")
        if path.is_file()
    )

    for path in corpus_paths:
        rows, parse_errors = _read_jsonl(path)
        errors.extend(parse_errors)
        relative = path.relative_to(model_root)
        file_counts = Counter()
        categories = Counter()
        for row in rows:
            all_rows += 1
            file_counts["records"] += 1
            source_value = row.get("source")
            license_value = row.get("license")
            if not isinstance(source_value, str) or not source_value.strip():
                provenance_missing_source += 1
            else:
                source_declarations[source_value.strip()] += 1
                if "original" not in source_value.casefold() and "my own" not in source_value.casefold():
                    non_project_source_declarations += 1
            if not isinstance(license_value, str) or not license_value.strip():
                provenance_missing_license += 1
            else:
                license_declarations[license_value.strip()] += 1
            if (
                isinstance(source_value, str) and source_value.strip()
                and isinstance(license_value, str) and license_value.strip()
            ):
                provenance_complete += 1
            category = row.get("skill_id") or row.get("skill") or row.get("category")
            if isinstance(category, str) and category:
                categories[category] += 1
                skill_counts[category]["source_records"] += 1

            # Source prompts and criteria are not gold answers.
            has_prompt = isinstance(row.get("prompt"), str) and bool(row["prompt"].strip())
            has_text = isinstance(row.get("text"), str) and bool(row["text"].strip())
            has_target = isinstance(row.get("answer"), str) and bool(row["answer"].strip())
            has_explanation = isinstance(row.get("explanation"), str) and bool(row["explanation"].strip())
            if has_prompt or has_text:
                file_counts["prompt_or_source_records"] += 1
            if has_target and has_explanation and row.get("verification_method"):
                file_counts["answer_packet_candidates"] += 1

            content = row.get("prompt") or row.get("text")
            if isinstance(content, str) and content.strip():
                digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
                if digest in unique_content:
                    duplicate_rows += 1
                    file_counts["duplicate_content"] += 1
                else:
                    unique_content.add(digest)

            if relative in PACKET_FILES:
                packet_records += 1
                result = verify_record(row)
                packet_statuses[result["status"]] += 1
                if result["status"] == "VERIFIED":
                    packet_verified[result["skill_id"]] += 1

        file_reports.append({
            "path": relative.as_posix(),
            **dict(sorted(file_counts.items())),
            "category_counts": dict(sorted(categories.items())),
        })

    registered_with_verified_answers = sorted(
        skill for skill in skills if packet_verified.get(skill, 0) > 0
    )
    skills_without_verified_answers = sorted(
        skill for skill in skills if packet_verified.get(skill, 0) == 0
    )
    return {
        "schema_version": "1.0.0",
        "tracked_jsonl_files": len(file_reports),
        "tracked_records": all_rows,
        "unique_prompt_or_source_texts": len(unique_content),
        "duplicate_prompt_or_source_rows": duplicate_rows,
        "jsonl_errors": errors,
        "registered_skills": len(skills),
        "skills_with_independently_verified_answer_packets": len(registered_with_verified_answers),
        "skills_without_independently_verified_answer_packets": skills_without_verified_answers,
        "verified_answer_packets": sum(packet_verified.values()),
        "answer_packet_records": packet_records,
        "answer_packet_status_counts": dict(sorted(packet_statuses.items())),
        "verified_answer_counts_by_skill": dict(sorted(packet_verified.items())),
        "provenance": {
            "records_with_source_and_license": provenance_complete,
            "records_missing_source": provenance_missing_source,
            "records_missing_license": provenance_missing_license,
            "non_project_source_declarations": non_project_source_declarations,
            "source_declaration_counts": dict(sorted(source_declarations.items())),
            "license_declaration_counts": dict(sorted(license_declarations.items())),
        },
        "files": file_reports,
        "training_eligible": False,
        "gates": {
            "corpus_inventory": "PASS" if not errors else "FAIL",
            "all_skill_answer_coverage": (
                "PASS" if not skills_without_verified_answers else "PENDING"
            ),
            "provenance_and_licence_review": (
                "PASS_PROJECT_ORIGIN_METADATA_COMPLETE"
                if provenance_complete == all_rows
                and provenance_missing_source == 0
                and provenance_missing_license == 0
                and non_project_source_declarations == 0
                else "PENDING_SOURCE_METADATA_REVIEW"
            ),
            "user_review_attestation": "PASS_USER_ATTESTED" if user_review_attested else "PENDING",
            "independent_human_review": (
                "USER_ATTESTED_NOT_INDEPENDENT" if user_review_attested else "PENDING"
            ),
            "privacy_and_secret_scan": "PENDING",
            "train_validation_test_leakage_audit": "PENDING",
            "comprehensive_training_eligibility": "BLOCKED",
        },
        "limitations": [
            "expected_answer_criteria and quality_criteria are rubrics, not verified gold answers",
            "expected_contains fixtures are weak output checks, not complete answer targets",
            "source text and prompts do not establish answer correctness",
            "user review is represented only by the separate user-reported attestation; it is not an independent third-party audit",
            "source provenance and declared licences must be checked against the actual source records",
            "inventory success does not authorize or start training",
        ],
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Inventory all tracked skill corpora.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = audit_corpora(args.root)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered)
    return 1 if report["jsonl_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
