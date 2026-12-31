# Dataset preparation workflow

The Studio JSONL preparation tool validates records, removes normalized duplicates, rejects common credential and PII patterns, and creates deterministic train/validation/test splits.

## Project-authored records

Use an explicit project-authored source prefix and a recognised project-original or CC0 licence declaration:

```json
{"text":"def greet(name): return f'Hello {name}'","source":"MY OWN VIP AI Code Studio original coding instruction examples, authored for this project","license":"Project-original educational content; authorized for this repository"}
```

## External records

External records must include the exact source identity, source URL, licence-evidence URL, creator attribution, and a matching entry in `engine/own_model/license_registry.json`. The registry is the authority: every external source starts as `pending_human_review` and is rejected from training until a human reviewer verifies the terms and changes that source's `review_status` to `approved`. A URL or a record-level status field alone is not approval.

The registry currently lists UCI Roman Urdu datasets 458 and 854, and MBPP. They are deliberately pending human review. Do not mark them approved until the relevant dataset card/official licence terms and intended training use have been checked.

## Run

From the `engine` directory:

```bash
python -m own_model.prepare_dataset --input data/raw.jsonl --output data/prepared
```

Outputs: `train.jsonl`, `validation.jsonl`, `test.jsonl`, and `dataset-report.json`.

## Phase 6 training gates

- The pipeline rejects common email and phone patterns and known credential formats. This is a baseline filter, not a guarantee that all personal data has been removed; review rejected records and source content.
- The Phase 6 workflow requires at least 1,000,000 unique records overall, with at least 800,000 train, 100,000 validation, and 100,000 held-out test records; 5,000,000 is the growth target. Oversampling does not count as additional unique records.
- It rejects cross-split exact duplicate records to reduce train/validation/test leakage. This is not semantic paraphrase detection; a separate near-duplicate/semantic audit is still required before claiming a corpus is free of paraphrase copies.
- All checked-in project-authored curricula and mechanically generated/template curricula carry `scale_eligible: false`. They remain available as supplementary SFT material, but are excluded from the 1,000,000-record genuine-corpus and language-coverage thresholds. This conservative rule prevents small hand-authored examples or templates from being presented as a large independently sourced corpus. Oversampled copies are never counted.
- Training is blocked while any external source is pending or rejected. Human licence review and dataset-quality gates must pass before model training starts.

**Limitations:** automated metadata checks cannot provide legal advice or independently prove ownership. Keep source snapshots, hashes, attribution, and review evidence with each dataset release. Benchmark quality still requires a separately curated, representative held-out suite.
