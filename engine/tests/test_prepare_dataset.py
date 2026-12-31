import json

import pytest

import own_model.prepare_dataset as dataset
from own_model.prepare_dataset import evaluate_quality_gate, prepare_file, prepare_records


def test_prepare_records_deduplicates_and_uses_disjoint_stable_splits():
    records = [{"text": f"Category: python\nLesson: sample {i}", "source": "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project", "license": "Project-original educational content; authorized for this repository"} for i in range(300)]
    records += [{"text": "Category: python\nLesson: sample 1", "source": "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project", "license": "Project-original educational content; authorized for this repository"}]
    first, report = prepare_records(records)
    second, second_report = prepare_records(records)
    assert report["accepted"] == 300
    assert report["duplicates"] == 1
    assert first == second
    assert report["split_counts"] == second_report["split_counts"]
    hashes = [item["content_sha256"] for split in first.values() for item in split]
    assert len(hashes) == len(set(hashes)) == 300
    assert all(report["split_counts"][name] > 0 for name in ("train", "validation", "test"))
    assert report["category_counts"] == {"python": 300}
    assert sum(report["category_split_counts"]["python"].values()) == 300
    assert report["license_counts"] == {"Project-original educational content; authorized for this repository": 300}


def test_prepare_records_rejects_missing_provenance_and_secret_like_text():
    splits, report = prepare_records([
        {"text": "no provenance", "source": "", "license": "MIT"},
        {"text": "token = 'ghp_abcdefghijklmnopqrstuvwxyz123456'", "source": "test", "license": "MIT"},
        {"text": "valid safe text", "source": "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project", "license": "Project-original educational content; authorized for this repository"},
    ])
    assert report["rejected"] == 2
    assert report["secret_flagged"] == 1
    assert sum(map(len, splits.values())) == 1
    assert "Rejected records require review before training." in report["warnings"]


def test_project_source_prefix_cannot_be_forged():
    splits, report = prepare_records([{
        "text": "not an approved project source",
        "source": "MY OWN project-authored arbitrary source",
        "license": "CC0-1.0",
    }])
    assert report["accepted"] == 0
    assert report["provenance_rejected"] == 1
    assert sum(map(len, splits.values())) == 0


def test_pii_filter_detects_phone_but_keeps_ip_addresses_and_dates():
    internal_source = "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project"
    internal_license = "Project-original educational content; authorized for this repository"
    rows = [
        {"text": "Call me at +92 300 1234567", "source": internal_source, "license": internal_license},
        {"text": "Use IP 192.168.100.200 on 2026-12-31", "source": internal_source, "license": internal_license},
        {"text": "Use version 3.11.18.2 in the example", "source": internal_source, "license": internal_license},
    ]
    splits, report = prepare_records(rows)
    assert report["pii_flagged"] == 1
    assert report["accepted"] == 2
    accepted = [item["text"] for values in splits.values() for item in values]
    assert any("192.168.100.200" in text for text in accepted)
    assert any("3.11.18.2" in text for text in accepted)


def test_prepare_records_requires_external_evidence_and_rejects_pii(monkeypatch):
    approved_entry = {
        "license": "CC-BY-4.0", "source_url": "https://example.org/dataset",
        "license_evidence_url": "https://example.org/licence", "attribution": "Dataset authors",
        "review_status": "approved",
        "reviewed_by": "Dataset Review Committee",
        "reviewed_at": "2026-12-31T00:00:00Z",
        "review_notes": "Synthetic test approval record; tests only.",
    }
    pending_entry = {**approved_entry, "review_status": "pending_human_review"}
    monkeypatch.setitem(dataset.LICENSE_REGISTRY, "External Dataset", approved_entry)
    monkeypatch.setitem(dataset.LICENSE_REGISTRY, "Pending External", pending_entry)
    splits, report = prepare_records([
        {
            "text": "external dataset sample",
            "source": "External Dataset",
            "license": "CC-BY-4.0",
            "source_url": "https://example.org/dataset",
            "attribution": "Dataset authors",
        },
        {
            "text": "Contact jane@example.org for details",
            "source": "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project",
            "license": "Project-original educational content; authorized for this repository",
        },
        {
            "text": "verified external example",
            "source": "External Dataset",
            "license": "CC-BY-4.0",
            "source_url": "https://example.org/dataset",
            "license_evidence_url": "https://example.org/licence",
            "license_review_status": "approved",
            "attribution": "Dataset authors",
        },
        {
            "text": "registry approved but record pending",
            "source": "External Dataset",
            "license": "CC-BY-4.0",
            "source_url": "https://example.org/dataset",
            "license_evidence_url": "https://example.org/licence",
            "license_review_status": "pending_human_review",
            "attribution": "Dataset authors",
        },
        {
            "text": "pending external example",
            "source": "Pending External",
            "license": "CC-BY-4.0",
            "source_url": "https://example.org/dataset",
            "license_evidence_url": "https://example.org/licence",
            "license_review_status": "approved",
            "attribution": "Dataset authors",
        },
    ])
    assert report["provenance_rejected"] == 3
    assert report["license_review_pending"] == 3
    assert report["pii_flagged"] == 1
    assert report["accepted"] == 1
    accepted = next(row for rows in splits.values() for row in rows)
    assert accepted["license_evidence_url"] == "https://example.org/licence"


def test_prepare_file_writes_splits_and_auditable_report(tmp_path):
    source = tmp_path / "input.jsonl"
    source.write_text("".join(json.dumps({"text": f"Category: javascript\ncode example {i}", "source": "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project", "license": "Project-original educational content; authorized for this repository"}) + "\n" for i in range(300)), encoding="utf-8")
    report = prepare_file(source, tmp_path / "out")
    assert report["accepted"] == 300
    assert report["input_records"] == 300
    assert len(report["input_sha256"]) == 64
    assert report["category_counts"] == {"javascript": 300}
    assert (tmp_path / "out" / "train.jsonl").is_file()
    assert (tmp_path / "out" / "validation.jsonl").is_file()
    assert (tmp_path / "out" / "test.jsonl").is_file()
    assert (tmp_path / "out" / "dataset-report.json").is_file()
    saved = json.loads((tmp_path / "out" / "dataset-report.json").read_text(encoding="utf-8"))
    assert saved["input_sha256"] == report["input_sha256"]


def test_prepare_records_reports_language_balance_and_corpus_scale():
    records = [
        {"text": "یہ ایک اردو سبق ہے۔", "source": "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project", "license": "Project-original educational content; authorized for this repository"},
        {"text": "Mujhe Python sikhao, yeh asaan hai.", "source": "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project", "license": "Project-original educational content; authorized for this repository"},
        {"text": "Category: python\\nprint('hello')", "source": "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project", "license": "Project-original educational content; authorized for this repository"},
    ]
    _, report = prepare_records(records)
    assert report["language_counts"]["urdu-script"] == 1
    assert report["language_counts"]["roman-urdu"] == 1
    assert report["language_counts"]["programming-code"] == 1
    assert report["dataset_scale_assessment"] == "small_prototype"
    assert any("below 10,000" in warning for warning in report["warnings"])


def test_dataset_quality_gate_enforces_minimum_records_and_language_coverage():
    records = [
        {"text": f"Category: python\\nprint('example {i}')", "source": "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project", "license": "Project-original educational content; authorized for this repository"}
        for i in range(300)
    ]
    _, report = prepare_records(records)
    assert evaluate_quality_gate(report, min_records=300, required_languages=["programming-code"],
                                 min_language_count=300) == []
    failures = evaluate_quality_gate(report, min_records=10_000,
                                     required_languages=["urdu-script", "roman-urdu"],
                                     min_language_count=100)
    assert len(failures) == 3

def test_external_review_requires_timezone_aware_human_timestamp(monkeypatch):
    approved_entry = {
        "license": "CC-BY-4.0",
        "source_url": "https://example.org/dataset",
        "license_evidence_url": "https://example.org/licence",
        "attribution": "Dataset authors",
        "review_status": "approved",
        "reviewed_by": "Authorized Maintainer",
        "reviewed_at": "2026-12-31T00:00:00Z",
        "review_notes": "Verified the source licence and intended training use.",
    }
    monkeypatch.setitem(dataset.LICENSE_REGISTRY, "Timestamp Test Dataset", approved_entry)
    record = {
        "text": "external dataset example",
        "source": "Timestamp Test Dataset",
        "license": "CC-BY-4.0",
        "source_url": "https://example.org/dataset",
        "license_evidence_url": "https://example.org/licence",
        "license_review_status": "approved",
        "attribution": "Dataset authors",
    }
    assert dataset._has_complete_provenance(record, "Timestamp Test Dataset", "CC-BY-4.0")

    approved_entry["reviewed_at"] = "2026-12-31T00:00:00"
    assert not dataset._has_complete_provenance(record, "Timestamp Test Dataset", "CC-BY-4.0")

    approved_entry["reviewed_at"] = "not-a-timestamp"
    assert not dataset._has_complete_provenance(record, "Timestamp Test Dataset", "CC-BY-4.0")

def test_prepare_records_preserves_synthetic_scale_ineligibility():
    source = "MY OWN VIP AI Code Studio original Phase 6 coding curriculum"
    license_name = "Project-original synthetic educational examples; authorized for this repository"
    splits, report = prepare_records([{
        "text": "Category: phase6-multi-file\nCreate a generated template example.",
        "source": source,
        "license": license_name,
        "scale_eligible": False,
    }])
    assert report["accepted"] == 1
    accepted = next(row for rows in splits.values() for row in rows)
    assert accepted["scale_eligible"] is False

def test_scale_audit_deduplicates_and_excludes_supplementary_records():
    audit = dataset.audit_scale_eligible_splits({
        "train": [
            {"text": "Roman Urdu example", "language": "roman-urdu"},
            {"text": "  roman   urdu EXAMPLE ", "language": "roman-urdu"},
            {"text": "Generated template", "language": "programming-code", "scale_eligible": False},
        ],
        "validation": [
            {"text": "اردو مثال", "language": "urdu-script"},
        ],
        "test": [
            {"text": "def unique_example(): return 1", "language": "programming-code"},
        ],
    })
    assert audit["raw_unique_split_counts_including_templates"] == {
        "train": 2, "validation": 1, "test": 1,
    }
    assert audit["scale_eligible_unique_split_counts"] == {
        "train": 1, "validation": 1, "test": 1,
    }
    assert audit["cross_split_overlap_counts"] == {
        "train": 0, "validation": 0, "test": 0,
    }
    assert audit["language_counts"] == {
        "programming-code": 1, "roman-urdu": 1, "urdu-script": 1,
    }


def test_scale_audit_detects_cross_split_duplicates_even_for_supplementary_records():
    audit = dataset.audit_scale_eligible_splits({
        "train": [
            {"text": "same record", "scale_eligible": False},
        ],
        "validation": [],
        "test": [
            {"text": " SAME   RECORD ", "language": "programming-code"},
        ],
    })
    assert audit["cross_split_overlap_counts"]["test"] == 1
    assert audit["scale_eligible_unique_split_counts"]["train"] == 0
    assert audit["scale_eligible_unique_split_counts"]["test"] == 1


def test_scale_audit_rejects_missing_splits_and_invalid_records():
    with pytest.raises(ValueError, match="Missing required dataset splits"):
        dataset.audit_scale_eligible_splits({"train": [], "validation": []})
    with pytest.raises(ValueError, match=r"test\[0\] must contain non-empty text"):
        dataset.audit_scale_eligible_splits({"train": [], "validation": [], "test": [{}]})

