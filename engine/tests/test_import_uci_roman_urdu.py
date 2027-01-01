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




def test_importer_redacts_email_url_phone_and_social_handles(tmp_path):
    source = tmp_path / "uci-458-contact-data.csv"
    source.write_text(
        '"Contact person@example.com, visit https://example.com, @sample_user or call 03001234567",positive\\n',
        encoding="utf-8",
    )
    output = tmp_path / "sanitized.jsonl"
    report = import_dataset(source, output, dataset="uci-458")
    rendered = output.read_text(encoding="utf-8")
    assert "person@example.com" not in rendered
    assert "https://example.com" not in rendered
    assert "@sample_user" not in rendered
    assert "03001234567" not in rendered
    assert all(token in rendered for token in ("<EMAIL>", "<URL>", "<HANDLE>", "<PHONE>"))
    assert report["privacy_redactions"] == {
        "email": 1, "phone": 1, "social_handle": 1, "url": 1
    }
    assert report["privacy_status"] == "automated_contact_redaction_applied_manual_review_still_required"


def test_importer_rejects_unicode_replacement_character_rows(tmp_path):
    source = tmp_path / "uci-458-corrupt.csv"
    source.write_text(
        '"Broken \\ufffd text",positive\\n'
        '"Clean review",negative\\n',
        encoding="utf-8",
    )
    output = tmp_path / "clean.jsonl"
    report = import_dataset(source, output, dataset="uci-458")
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert report["accepted"] == 1
    assert report["privacy_rejected_unicode_rows"] == 1
    assert all("\\ufffd" not in row["text"] for row in rows)
