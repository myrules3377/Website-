import json
from pathlib import Path

from own_model.reasoning_curriculum import build_corpus, generate_examples


def _read(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_reasoning_corpus_is_deterministic_balanced_and_has_disjoint_splits(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    report1 = build_corpus(first, per_category=30, seed=12345)
    report2 = build_corpus(second, per_category=30, seed=12345)
    assert report1 == report2
    assert report1["total"] == 210
    train, validation, test = (_read(first / name) for name in ("train.jsonl", "validation.jsonl", "test.jsonl"))
    assert len(train) + len(validation) + len(test) == 210
    hashes = [{row["text"] for row in rows} for rows in (train, validation, test)]
    assert hashes[0].isdisjoint(hashes[1])
    assert hashes[0].isdisjoint(hashes[2])
    assert hashes[1].isdisjoint(hashes[2])
    assert all(row["source"] and row["license"] == "Project-original synthetic educational examples; authorized for this repository" for row in train + validation + test)
    assert {row["category"] for row in train + validation + test} == {
        "multi-step-arithmetic-en", "multi-step-arithmetic-roman-urdu",
        "multi-step-arithmetic-urdu", "transitive-deduction",
        "ordering-constraints", "python-code-tracing", "conditional-logic",
    }


def test_reasoning_benchmark_uses_heldout_examples_only(tmp_path):
    out = tmp_path / "corpus"
    build_corpus(out, per_category=20, seed=99)
    heldout = _read(out / "test.jsonl")
    benchmark = _read(out / "reasoning-benchmark.jsonl")
    assert len(benchmark) == len(heldout)
    assert all("expected_answer" in task for task in benchmark)
    assert {task["expected_answer"] for task in benchmark}
    assert all(task["prompt"] and task["category"] for task in benchmark)


def test_generate_examples_rejects_too_small_splits():
    import pytest
    with pytest.raises(ValueError, match="at least 3"):
        generate_examples(2, seed=1)
