# Original model starter: training and inference

## What is implemented
- Lossless UTF-8 byte tokenizer with reserved PAD/BOS/EOS IDs. This handles Roman Urdu, English, Urdu script, and source-code bytes without a pre-trained vocabulary.
- Compact decoder-only causal Transformer initialized from random weights.
- JSONL dataset loader and reproducible starter training loop with configurable width, layers, heads, context, batch size, steps, seed, and CPU/CUDA selection.
- Checkpoint plus model manifest and SHA-256 digest.
- Inference loader that checks the manifest and checkpoint digest before loading weights, plus bounded autoregressive generation.

This is a first engineering baseline, not a trained or capable coding assistant yet. Byte tokenization is simple but inefficient compared with a trained subword tokenizer. A small scratch-trained network will need substantial high-quality data and evaluation to become useful.

## Dataset format
Create a UTF-8 JSONL file. Each line is one JSON object with a non-empty `text` field:

```jsonl
{"text":"User: Python mein list reverse kaise karte hain?\\nAssistant: values = items[::-1]"}
{"text":"User: C++ vector ka example do\\nAssistant: #include <vector>\\nint main() { std::vector<int> values{1, 2, 3}; }"}
{"text":"User: اردو میں متغیر کیا ہوتا ہے؟\\nAssistant: متغیر ایک نام زدہ جگہ ہے جہاں ڈیٹا محفوظ ہوتا ہے۔"}
```

Only include examples you created or public datasets whose licence permits the intended use. Keep a separate held-out evaluation file; do not train on it. Record exact source and licence information in the CLI argument.

## Install training dependencies

From the repository root in a Python 3.11 environment:

```sh
python -m pip install -r engine/requirements-training.txt
```

PyTorch installation size and hardware compatibility vary by platform. On a phone, use a suitable cloud GPU or CPU environment for training if native PyTorch is unavailable. Android is the intended offline inference target, not the assumed training machine.

## Run a small smoke experiment

```sh
python -m engine.own_model.train --data ./my-coding-data.jsonl --output ./models/own-model --steps 20 --batch-size 2 --context 64 --width 64 --layers 2 --heads 2 --dataset-source "User-created examples; owner permission"
`

For a real run, increase steps and dataset size only after measuring memory and validation quality. The current starter loop is a smoke-training baseline; it does not yet provide a production-grade data pipeline, distributed training, or a full held-out benchmark suite.

## Load and generate

```python
from pathlib import Path
from engine.own_model.inference import load_owned_model, generate_text

model, tokenizer, manifest = load_owned_model(Path("models/own-model"), device="cpu")
print(generate_text(model, tokenizer, "User: Python function banao jo list sort kare\\nAssistant:"))
```

The model must be trained first. Randomly initialized weights will produce meaningless output. Keep checkpoints and manifests together; inference refuses a mismatched checkpoint hash.

## Current limitations
- No trained weights are committed to the repository.
- No held-out evaluation threshold has yet been achieved or claimed.
- No online inference deployment or Android native/offline runtime integration is completed by these files alone.
- Quantization, efficient KV caching, retrieval of versioned library documentation, and sandboxed code execution remain implementation work in the final master phase.


## Use the owned-model API

After installing the training extra and placing a trained checkpoint plus its manifest under the configured `OWN_MODEL_HOME` directory (default: `engine/models/own-model` when starting the API from the `engine` folder), the FastAPI engine exposes:

```http
POST /own-model/generate
Content-Type: application/json

{
  "prompt": "def add(a, b):",
  "max_new_tokens": 64,
  "temperature": 0.8,
  "top_k": 40
}
```

The route loads the project checkpoint through the SHA-256/provenance-verifying loader and runs bounded CPU inference. It returns the model identity, training-step metadata, generated output, and the manifest warning. If PyTorch or a valid checkpoint is missing, it returns HTTP 503 with a clear reason. This endpoint is a low-level text-generation route; it does not turn the tiny smoke model into an instruction-following coding assistant.
