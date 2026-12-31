import json

from own_model.import_uci_roman_urdu import import_dataset


def test_uci_458_import_preserves_evidence_and_pending_review_state(tmp_path):
    source = tmp_path / "uci-458.csv"
    source.write_text(
        "This movie is really good,positive\n"
        "This product is very bad,negative\n",
        encoding="utf-8",
    )
    output = tmp_path / "uci-458.jsonl"
    report = import_dataset(source, output, dataset="uci-458")
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert report["accepted"] == 2
    assert report["license_review_status"] == "pending_human_review"
    assert all(row["license_review_status"] == "pending_human_review" for row in rows)
    assert all(row["source_url"].startswith("https://") for row in rows)
    assert all(row["license_evidence_url"] == row["source_url"] for row in rows)
    assert all(row["attribution"] == row["source"] for row in rows)


def test_uci_importer_masks_phone_patterns_and_keeps_provenance_pending(tmp_path):
    source = tmp_path / "uci-458-privacy.csv"
    source.write_text(
        '"Call 03001234567 for details",positive\n'
        '"No contact details here",negative\n',
        encoding="utf-8",
    )
    output = tmp_path / "privacy.jsonl"
    report = import_dataset(source, output, dataset="uci-458")
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert report["license_review_status"] == "pending_human_review"
    assert any("<PHONE>" in row["text"] for row in rows)

def test_review_timestamp_must_include_timezone():
    from own_model.import_uci_roman_urdu import _valid_review_timestamp

    assert _valid_review_timestamp("2026-12-31T12:30:00Z")
    assert _valid_review_timestamp("2026-12-31T12:30:00+05:00")
    assert not _valid_review_timestamp("2026-12-31T12:30:00")
    assert not _valid_review_timestamp("not-a-timestamp")

