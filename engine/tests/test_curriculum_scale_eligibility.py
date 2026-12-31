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

def test_every_checked_in_project_authored_curriculum_is_scale_ineligible():
    root = Path(__file__).parents[1] / "own_model" / "curriculum"
    for filename in ("multilingual_foundations.jsonl", "coding_instruction_pairs.jsonl", "ethical_cybersecurity.jsonl"):
        rows = [json.loads(line) for line in (root / filename).read_text(encoding="utf-8").splitlines() if line.strip()]
        assert rows, filename
        assert all(row.get("scale_eligible") is False for row in rows), filename
        if filename == "ethical_cybersecurity.jsonl":
            assert all(row["license"] == "Project-original educational content; authorized for this repository" for row in rows)

def test_project_authored_corpora_pass_provenance_but_not_scale_threshold():
    root = Path(__file__).parents[1] / "own_model" / "curriculum"
    rows = []
    for filename in ("multilingual_foundations.jsonl", "coding_instruction_pairs.jsonl", "ethical_cybersecurity.jsonl"):
        rows.extend(
            json.loads(line)
            for line in (root / filename).read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    rows.extend(reasoning_curriculum.generate_examples(2, seed=20261231))
    rows.extend(phase6_coding_curriculum.records())

    splits, report = prepare_records(rows)
    assert report["provenance_rejected"] == 0
    assert report["accepted"] + report["duplicates"] == len(rows)
    assert all(
        record.get("scale_eligible") is False
        for split_rows in splits.values()
        for record in split_rows
    )

