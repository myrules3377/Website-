# Own-model experiments

## CPU smoke experiment

The GitHub Actions workflow **Own Model CPU Smoke Experiment** is a reproducible integration check. It:

1. Creates a tiny, explicitly synthetic dataset containing short English, Roman Urdu, Urdu-script and code strings.
2. Initializes the project's own small causal Transformer from random weights.
3. Runs 12 CPU training steps with a fixed seed.
4. saves a checkpoint, tokenizer and SHA-256 manifest.
5. reloads the checkpoint through the hash-verifying inference loader and generates a short continuation.
6. uploads the experiment output as the `own-model-cpu-smoke-experiment` workflow artifact.

This is a pipeline experiment only. The synthetic strings are not a useful coding corpus. The resulting checkpoint is not a capable coding assistant, not a production model, and not a trained release model. It must never be used to claim proficiency across programming languages.

## How to run a real training experiment

Prepare a UTF-8 JSONL dataset with one object per line:

```json
{"text":"A permitted training example goes here."}
```

Record the source and licence for every dataset in a provenance manifest before mixing it into training. Keep a held-out evaluation split separate. Do not train on private code, secrets, personal information, leaked material, or content whose reuse rights are unclear.

Install the training requirements and run the CLI from the repository root:

```sh
python -m pip install -r engine/requirements-training.txt
PYTHONPATH=engine python -m own_model.train \
  --data path/to/train.jsonl \
  --output models/own-model \
  --steps 1000 --batch-size 8 --context 128 \
  --width 128 --layers 4 --heads 4 \
  --dataset-source "Dataset name, version, URL and licence"
```

The starter trainer currently reports training loss but does not provide a full held-out benchmark suite, instruction-tuning stage, retrieval layer, Android conversion, or production serving system. A lower training loss alone is not proof of coding quality. Those remain required before a useful model release.

## Resource notes

Start with small CPU smoke tests to verify correctness. For meaningful training, measure peak RAM/VRAM, tokens per second, validation loss, and held-out task performance before increasing model size. Cloud GPU use requires a separately provisioned environment and budget; this repository does not provision compute automatically.
