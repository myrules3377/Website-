import json

from own_model.prepare_dataset import evaluate_quality_gate, prepare_file, prepare_records


def test_prepare_records_deduplicates_and_uses_disjoint_stable_splits():
    records = [{"text": f"Category: python\nLesson: sample {i}", "source": "Original classroom examples", "license": "CC0"} for i in range(300)]
    records += [{"text": "Category: python\nLesson: sample 1", "source": "Original classroom examples", "license": "CC0"}]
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
    assert report["license_counts"] == {"CC0": 300}


def test_prepare_records_rejects_missing_provenance_and_secret_like_text():
    splits, report = prepare_records([
        {"text": "no provenance", "source": "", "license": "MIT"},
        {"text": "token = 'ghp_abcdefghijklmnopqrstuvwxyz123456'", "source": "test", "license": "MIT"},
        {"text": "valid safe text", "source": "authored test", "license": "CC0"},
    ])
    assert report["rejected"] == 2
    assert report["secret_flagged"] == 1
    assert sum(map(len, splits.values())) == 1
    assert "Rejected records require review before training." in report["warnings"]


def test_prepare_file_writes_splits_and_auditable_report(tmp_path):
    source = tmp_path / "input.jsonl"
    source.write_text("".join(json.dumps({"text": f"Category: javascript\ncode example {i}", "source": "authored", "license": "CC0"}) + "\n" for i in range(300)), encoding="utf-8")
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
        {"text": "یہ ایک اردو سبق ہے۔", "source": "author", "license": "CC0"},
        {"text": "Mujhe Python sikhao, yeh asaan hai.", "source": "author", "license": "CC0"},
        {"text": "Category: python\\nprint('hello')", "source": "author", "license": "CC0"},
    ]
    _, report = prepare_records(records)
    assert report["language_counts"]["urdu-script"] == 1
    assert report["language_counts"]["roman-urdu"] == 1
    assert report["language_counts"]["programming-code"] == 1
    assert report["dataset_scale_assessment"] == "small_prototype"
    assert any("below 10,000" in warning for warning in report["warnings"])


def test_dataset_quality_gate_enforces_minimum_records_and_language_coverage():
    records = [
        {"text": f"Category: python\\nprint('example {i}')", "source": "author", "license": "CC0"}
        for i in range(300)
    ]
    _, report = prepare_records(records)
    assert evaluate_quality_gate(report, min_records=300, required_languages=["programming-code"],
                                 min_language_count=300) == []
    failures = evaluate_quality_gate(report, min_records=10_000,
                                     required_languages=["urdu-script", "roman-urdu"],
                                     min_language_count=100)
    assert len(failures) == 3
