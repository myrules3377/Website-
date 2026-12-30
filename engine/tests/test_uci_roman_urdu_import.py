import json
from pathlib import Path
from own_model.import_uci_roman_urdu import import_dataset


def test_import_uci_458_csv_adds_cc_by_attribution_and_classification_prompt(tmp_path):
    source = tmp_path / "roman_urdu.csv"
    source.write_text(
        '"mujhe yeh film achi lagi",positive\n'
        '"yeh product bekaar hai",negative\n'
        '"mujhe yeh film achi lagi",positive\n'
        '"",neutral\n',
        encoding="utf-8",
    )
    output = tmp_path / "training.jsonl"
    report = import_dataset(source, output, dataset="uci-458")
    records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert report["accepted"] == 2
    assert report["duplicates"] + report["malformed"] == 2
    assert len(records) == 2
    assert records[0]["license"] == "CC-BY-4.0"
    assert records[0]["language"] == "roman-urdu"
    assert all(record["source_url"].startswith("https://archive.ics.uci.edu/") for record in records)
    assert any("Sentiment: positive" in record["text"] for record in records)


def test_import_uci_854_tsv_uses_label_then_review_column_order(tmp_path):
    source = tmp_path / "rusad.tsv"
    source.write_text("positive\tbohat achi service\nnegative\tservice bilkul achi nahi\n", encoding="utf-8")
    output = tmp_path / "rusad.jsonl"
    report = import_dataset(source, output, dataset="uci-854")
    records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert report["accepted"] == 2
    assert any("Review: bohat achi service" in record["text"] and "Sentiment: positive" in record["text"] for record in records)
    assert all(record["license"] == "CC-BY-4.0" for record in records)
    assert {record["category"] for record in records} == {
        "sentiment-classification-positive", "sentiment-classification-negative"
    }


def test_import_rejects_ambiguous_columns(tmp_path):
    source = tmp_path / "bad.csv"
    source.write_text("one,two\n", encoding="utf-8")
    try:
        import_dataset(source, tmp_path / "out.jsonl", dataset="uci-458", text_column=1, label_column=1)
    except ValueError as exc:
        assert "different" in str(exc)
    else:
        raise AssertionError("Expected invalid column configuration to be rejected")


def test_import_caps_each_label_deterministically(tmp_path):
    source = tmp_path / "balanced.csv"
    rows = []
    for label in ("positive", "negative", "neutral"):
        for i in range(12):
            rows.append(f'"{label} review number {i}",{label}')
    source.write_text("\n".join(rows) + "\n", encoding="utf-8")
    out1, out2 = tmp_path / "one.jsonl", tmp_path / "two.jsonl"
    report1 = import_dataset(source, out1, dataset="uci-458", max_per_label=4, seed=2026)
    report2 = import_dataset(source, out2, dataset="uci-458", max_per_label=4, seed=2026)
    assert report1["accepted"] == 12
    assert report1["imported_by_label"] == {"negative": 4, "neutral": 4, "positive": 4}
    assert report1["available_by_label"] == report2["available_by_label"]
    assert report1["imported_by_label"] == report2["imported_by_label"]
    assert report1["input_sha256"] == report2["input_sha256"]
    assert out1.read_bytes() == out2.read_bytes()


def test_import_skips_declared_header(tmp_path):
    source = tmp_path / "header.csv"
    source.write_text("review,sentiment\n\"achi film\",positive\n", encoding="utf-8")
    output = tmp_path / "header.jsonl"
    report = import_dataset(source, output, dataset="uci-458", has_header=True)
    assert report["accepted"] == 1
    assert report["malformed"] == 0


def test_import_normalizes_documented_uci_458_label_typo_and_masks_phone_numbers(tmp_path):
    source = tmp_path / "known-variants.csv"
    source.write_text(
        '"film achi hai contact 03001234567",Neative\n'
        '"service buri hai phone +92 300 1234567",Negative\n',
        encoding="utf-8",
    )
    output = tmp_path / "normalized.jsonl"
    report = import_dataset(source, output, dataset="uci-458")
    records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert report["accepted"] == 2
    assert all(record["category"] == "sentiment-classification-negative" for record in records)
    assert all("03001234567" not in record["text"] for record in records)
    assert all("+92 300 1234567" not in record["text"] for record in records)
    assert all("<PHONE>" in record["text"] for record in records)


def test_rusad_file_column_order_matches_official_label_tab_review_layout(tmp_path):
    source = tmp_path / "Dataset 11000 Reviews.tsv"
    source.write_text(
        "pos\tbohat acha hai\n"
        "neg\tbilkul acha nahi\n",
        encoding="utf-8",
    )
    output = tmp_path / "rusad.jsonl"
    report = import_dataset(source, output, dataset="uci-854", max_per_label=10)
    records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert report["accepted"] == 2
    assert report["imported_by_label"] == {"negative": 1, "positive": 1}
    assert {record["text"].splitlines()[-1] for record in records} == {
        "Sentiment: positive", "Sentiment: negative"
    }


def test_import_drops_every_copy_when_same_review_has_conflicting_labels(tmp_path):
    source = tmp_path / "conflicting.csv"
    source.write_text(
        '"same review text",positive\\n'
        '"same review text",negative\\n'
        '"independent review",positive\\n',
        encoding="utf-8",
    )
    output = tmp_path / "clean.jsonl"
    report = import_dataset(source, output, dataset="uci-458")
    records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert report["conflicting_duplicate_labels"] == 1
    assert report["accepted"] == 1
    assert len(records) == 1
    assert "independent review" in records[0]["text"]
