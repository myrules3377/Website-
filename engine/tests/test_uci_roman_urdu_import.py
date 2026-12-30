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
    assert report["rejected_or_duplicate"] == 2
    assert len(records) == 2
    assert records[0]["license"] == "CC-BY-4.0"
    assert records[0]["language"] == "roman-urdu"
    assert records[0]["source_url"].startswith("https://archive.ics.uci.edu/")
    assert "Sentiment: positive" in records[0]["text"]


def test_import_uci_854_tsv_uses_label_then_review_column_order(tmp_path):
    source = tmp_path / "rusad.tsv"
    source.write_text("positive\tbohat achi service\nnegative\tservice bilkul achi nahi\n", encoding="utf-8")
    output = tmp_path / "rusad.jsonl"
    report = import_dataset(source, output, dataset="uci-854")
    records = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
    assert report["accepted"] == 2
    assert "Review: bohat achi service" in records[0]["text"]
    assert "Sentiment: positive" in records[0]["text"]
    assert records[1]["license"] == "CC-BY-4.0"


def test_import_rejects_ambiguous_columns(tmp_path):
    source = tmp_path / "bad.csv"
    source.write_text("one,two\n", encoding="utf-8")
    try:
        import_dataset(source, tmp_path / "out.jsonl", dataset="uci-458", text_column=1, label_column=1)
    except ValueError as exc:
        assert "different" in str(exc)
    else:
        raise AssertionError("Expected invalid column configuration to be rejected")
