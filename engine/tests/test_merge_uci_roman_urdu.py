import json
from pathlib import Path
from own_model.merge_uci_roman_urdu import merge_files


def _record(text, digest, label, source):
    return {
        "text": f"Category: roman-urdu-sentiment-classification-{label}\nReview: {text}\nSentiment: {label}",
        "source": source,
        "source_url": f"https://example.invalid/{source}",
        "license_evidence_url": f"https://example.invalid/licence/{source}",
        "license_review_status": "pending_human_review",
        "attribution": source,
        "license": "CC-BY-4.0",
        "category": f"sentiment-classification-{label}",
        "original_record_sha256": digest,
    }


def test_merge_removes_same_label_duplicates_and_preserves_all_attribution(tmp_path):
    first = tmp_path / "a.jsonl"
    second = tmp_path / "b.jsonl"
    first.write_text(json.dumps(_record("same", "hash-a", "positive", "UCI 458")) + "\n", encoding="utf-8")
    second.write_text(
        json.dumps(_record("same", "hash-a", "positive", "RUSAD")) + "\n" +
        json.dumps(_record("different", "hash-b", "negative", "RUSAD")) + "\n",
        encoding="utf-8",
    )
    output = tmp_path / "merged.jsonl"
    report = merge_files([first, second], output)
    records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert report["accepted"] == 2
    assert report["same_label_duplicates_removed"] == 1
    assert "UCI 458" in records[0]["attribution"] or "UCI 458" in records[1]["attribution"]
    assert any("RUSAD" in record["attribution"] and "UCI 458" in record["attribution"] for record in records)
    merged = next(record for record in records if "UCI 458" in record["source"])
    assert len(merged["license_evidence_url"].split(" | ")) == 2
    assert merged["license_review_status"] == "pending_human_review"


def test_merge_drops_all_reviews_with_conflicting_cross_source_labels(tmp_path):
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    a.write_text(json.dumps(_record("review", "same-hash", "positive", "UCI 458")) + "\n", encoding="utf-8")
    b.write_text(json.dumps(_record("review", "same-hash", "negative", "RUSAD")) + "\n", encoding="utf-8")
    out = tmp_path / "out.jsonl"
    report = merge_files([a, b], out)
    assert report["accepted"] == 0
    assert report["conflicting_label_records_dropped"] == 2
    assert out.read_text(encoding="utf-8") == ""

def test_merge_report_reflects_approved_status_only_when_all_records_are_approved(tmp_path):
    source = tmp_path / "approved.jsonl"
    record = _record("review", "hash-approved", "positive", "UCI 458")
    record["license_review_status"] = "approved"
    source.write_text(json.dumps(record) + "\\n", encoding="utf-8")

    report = merge_files([source], tmp_path / "approved-merged.jsonl")
    assert report["license_review_status"] == "approved"

