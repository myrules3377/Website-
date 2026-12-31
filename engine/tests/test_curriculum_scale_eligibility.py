import json
from pathlib import Path

from own_model import coding_curriculum, phase6_coding_curriculum, reasoning_curriculum
from own_model.prepare_dataset import prepare_records


def test_generated_curricula_are_excluded_from_genuine_corpus_scale():
    assert all(row.get("scale_eligible") is False for row in coding_curriculum.records())
    assert all(row.get("scale_eligible") is False for row in phase6_coding_curriculum.records())
    assert all(
        row.get("scale_eligible") is False
        for row in reasoning_curriculum.generate_examples(3, seed=20261230)
    )


def test_repeated_coding_problem_solving_lessons_are_scale_ineligible():
    path = Path(__file__).parents[1] / "own_model" / "curriculum" / "multilingual_foundations.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    lessons = [row for row in rows if "Category: coding-problem-solving" in row.get("text", "")]
    assert len(lessons) == 200
    assert all(row.get("scale_eligible") is False for row in lessons)
    splits, report = prepare_records(lessons)
    assert report["accepted"] == 200
    assert report["provenance_rejected"] == 0
    assert all(row.get("scale_eligible") is False for values in splits.values() for row in values)
