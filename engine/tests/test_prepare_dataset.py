import json
from pathlib import Path

import pytest

from own_model.prepare_dataset import prepare_dataset


def write_jsonl(path: Path, values: list[str]) -> None:
    path.write_text("".join(json.dumps({"text": value}, ensure_ascii=False) + "\n" for value in values), encoding="utf-8")


def test_prepare_dataset_deduplicates_and_creates_disjoint_splits(tmp_path):
    source = tmp_path / "source.jsonl"
    write_jsonl(source, [f"sample {i}" for i in range(30)] + ["sample 1", " sample   2 "])
    report = prepare_dataset(source, tmp_path / "out", provenance="Original educational examples; authored for this test.")
    assert report["unique_examples"] == 30
    assert report["duplicates_removed"] == 2
    splits = [json.loads(line)["text"] for name in ("train", "validation", "test") for line in (tmp_path / "out" / f"{name}.jsonl").read_text().splitlines()]
    assert len(splits) == len(set(splits)) == 30
    assert report["split_overlap"] is False


def test_prepare_dataset_rejects_missing_provenance_and_tiny_data(tmp_path):
    source = tmp_path / "source.jsonl"
    write_jsonl(source, [f"sample {i}" for i in range(5)])
    with pytest.raises(ValueError, match="source/licence"):
        prepare_dataset(source, tmp_path / "out", provenance="")
    with pytest.raises(ValueError, match="Need at least"):
        prepare_dataset(source, tmp_path / "out", provenance="Original test corpus.")


def test_prepare_dataset_rejects_invalid_records(tmp_path):
    source = tmp_path / "source.jsonl"
    source.write_text('{"text": ""}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="non-empty"):
        prepare_dataset(source, tmp_path / "out", provenance="Original test corpus.")
