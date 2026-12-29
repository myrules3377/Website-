# MY OWN original coding model — local workflow

This is a from-scratch, small decoder-only Transformer. It starts with random weights. It is **not** a pretrained foundation model, and a short training run is not expected to produce useful coding ability.

## 1. Install the optional training runtime

From the repository root, use Python 3.11 and install the optional training dependencies:

```bash
python -m pip install -r engine/requirements-training.txt
```

PyTorch installation can be platform-specific. Use the official PyTorch installation selector for the correct CPU/CUDA build. Do not assume CUDA is available on a phone.

## 2. Prepare licensed training data

Create UTF-8 JSONL files where each non-empty line is an object with a non-empty `text` property. Use only original, user-created, or properly licensed material. Keep training and held-out evaluation files separate; never evaluate on the same examples used for training.

The repository curriculum is a small educational seed corpus, not a sufficient large-scale coding dataset.

## 3. Train a small experimental checkpoint

Run from the `engine` directory:

```bash
python -m own_model.train \
  --data own_model/curriculum/multilingual_foundations.jsonl \
  --output models/own-model \
  --steps 100 \
  --batch-size 2 \
  --context 64 \
  --width 64 \
  --layers 2 \
  --heads 2 \
  --dataset-source "Project-original educational seed corpus"
```

This is only a smoke-scale experiment. Increase data, model size, training time and evaluation coverage on suitable hardware before making any capability claim. Never commit private datasets or large checkpoint files to the public repository.

Training can be resumed from a checkpoint created by this trainer. Keep the exact same training dataset and model dimensions; the trainer checks the dataset SHA-256 fingerprint and refuses a mismatched dataset.

```bash
python -m own_model.train \
  --data own_model/curriculum/multilingual_foundations.jsonl \
  --resume-from models/own-model/checkpoint.pt \
  --output models/own-model-resumed \
  --steps 100 \
  --batch-size 2 \
  --gradient-accumulation-steps 4 \
  --context 64 \
  --width 64 \
  --layers 2 \
  --heads 2 \
  --dataset-source "Same project-authored curriculum"
```

The checkpoint retains optimizer state and the cumulative step count. Resuming writes a new output directory, so the source checkpoint is not overwritten.

## 4. Evaluate on a separate held-out JSONL file

```bash
python -m own_model.evaluate \
  --model-dir models/own-model \
  --data /path/to/held-out-coding-examples.jsonl \
  --output models/own-model/evaluation.json
```

Perplexity is a diagnostic signal, not proof that generated programs work. Use representative coding tasks, syntax checks, tests, and human review.

## 5. Start the local engine

From the `engine` directory:

```bash
OWN_MODEL_HOME=./models/own-model uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open the Studio, enter `http://127.0.0.1:8000` in the Local engine field and press **Connect**. The Studio only enables **Run original model** when the local API reports a manifest, weights and matching SHA-256 checkpoint hash.

The API loads the original project checkpoint directly. It does not silently substitute a third-party model. If the checkpoint is missing, the UI reports that honestly.

## Current limitations

- The architecture and training loop are research foundations, not a competitive universal coding model.
- Byte-level tokenization is lossless but inefficient.
- The seed corpus is far too small to establish broad coding competence.
- Checkpoint hash verification proves file integrity, not model quality.
- The browser-hosted Studio cannot train a large model by itself.
- Local API inference requires a compatible Python/PyTorch environment and installed checkpoint.
- Phone performance and memory limits must be measured on the actual device before claiming mobile suitability.
