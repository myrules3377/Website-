import json
from pathlib import Path

from own_model.corpus_safety_audit import audit_corpus_safety


def test_detects_secrets_pii_and_cross_split_duplicates_without_echoing_values(tmp_path: Path):
    curriculum = tmp_path / "curriculum"
    curriculum.mkdir()
    rows = [
        {"split": "train", "prompt": "same prompt", "note": "contact person@example.org"},
        {"split": "test", "prompt": "same prompt", "note": "password=supersecretvalue123456"},
    ]
    (curriculum / "sample.jsonl").write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8"
    )

    report = audit_corpus_safety(tmp_path)

    assert report["records_scanned"] == 2
    assert report["privacy_secret_findings"]["pii_candidate:email"] == 1
    assert report["privacy_secret_findings"]["secret:generic_assignment"] == 1
    assert len(report["cross_split_exact_text_duplicates"]) == 1
    assert report["gates"]["cross_split_exact_duplicates"] == "FAIL"
    assert "supersecretvalue123456" not in json.dumps(report)


def test_missing_split_metadata_fails_closed(tmp_path: Path):
    curriculum = tmp_path / "curriculum"
    curriculum.mkdir()
    (curriculum / "sample.jsonl").write_text(
        json.dumps({"prompt": "no split"}) + "\n", encoding="utf-8"
    )

    report = audit_corpus_safety(tmp_path)

    assert report["gates"]["split_metadata"] == "PENDING"
    assert report["gates"]["training_eligible"] == "BLOCKED"
