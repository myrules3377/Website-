from own_model.prepare_dataset import prepare_records


def test_prepare_dataset_requires_provenance_and_deduplicates():
    records = [
        {"text": "print('Hello')", "source": "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project", "license": "Project-original educational content; authorized for this repository"},
        {"text": "  PRINT('hello')  ", "source": "MY OWN VIP AI Code Studio original coding instruction examples, authored for this project", "license": "Project-original educational content; authorized for this repository"},
        {"text": "missing provenance"},
    ]
    splits, report = prepare_records(records)
    assert report["accepted"] == 1
    assert report["duplicates"] == 1
    assert report["rejected"] == 1
    assert sum(map(len, splits.values())) == 1


def test_prepare_dataset_rejects_detected_secret():
    splits, report = prepare_records([{
        "text": "token = 'ghp_ABCDEFGHIJKLMNOPQRSTUVWXYZ123456'",
        "source": "test fixture", "license": "MIT"
    }])
    assert report["secret_flagged"] == 1
    assert report["accepted"] == 0
    assert sum(map(len, splits.values())) == 0
