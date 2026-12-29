# Dataset preparation workflow

The Studio repository includes a deterministic JSONL preparation tool. It requires each example to include `text`, `source`, and `license` metadata; normalizes and deduplicates examples; rejects empty/missing provenance; flags common credential patterns; and assigns examples to stable train/validation/test splits.

Example input record:

```json
{"text":"def greet(name): return f'Hello {name}'","source":"Written by the project owner","license":"LicenseRef-UserCreated"}
```

Run from the `engine` directory:

```bash
python -m own_model.prepare_dataset --input data/raw.jsonl --output data/prepared
```

Outputs: `train.jsonl`, `validation.jsonl`, `test.jsonl`, and `dataset-report.json`.

**Important limitations:** the tool does not download datasets, independently verify licence claims, prove ownership, or guarantee that all splits contain enough examples. Review every source and licence before training. Never add private repositories, credentials, personal data, or data with unclear reuse rights. The deterministic split is a starter pipeline; benchmark quality still requires a separately curated, representative held-out suite.
