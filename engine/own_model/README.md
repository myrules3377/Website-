# MY OWN original coding model — offline research engine

This folder contains the project-owned, from-scratch decoder-only Transformer. It does not download third-party model weights and does not call an online AI API. The model starts from random initialization: architecture and working code do **not** imply that it has useful intelligence.

## Implemented foundation

- Versioned Transformer: legacy V1 learned-absolute checkpoints remain loadable; V2 adds RoPE; V3 adds RoPE + GQA + RMSNorm + SwiGLU.
- Configurable context window (training CLI defaults to 512 tokens; model API defaults to 1024). RoPE is not tied to a fixed position-embedding table.
- Pre-normalized residual blocks, tied token/output embeddings and PyTorch scaled-dot-product attention. GQA stores fewer K/V heads in its cache to reduce decode memory and uses native SDPA GQA when the installed PyTorch supports it, with a compatible fallback for older releases.
- KV-cache for incremental generation, with a rolling context window to bound cache memory.
- Lossless UTF-8 byte tokenizer and optional corpus-trained byte-level BPE tokenizer with merge-table serialization.
- Checkpoint SHA-256 validation, optimizer-state resume, Python/CPU/CUDA RNG-state restoration, training-dataset and tokenizer fingerprints.
- Main training loop uses completion-only supervised fine-tuning when records include a prompt/completion boundary; prompt and padding labels are masked with the standard ignore index. Validation scores completion tokens only. Records without an instruction boundary retain next-token language-model training.
- Training and held-out validation records require per-record `source` and `license` declarations.
- A deterministic 7-category reasoning curriculum generator: multi-step arithmetic in English/Urdu/Roman Urdu, transitive deduction, conditional logic, ordering constraints and Python code tracing. Every generated benchmark task has an exact expected answer.
- Two inference modes in the existing Studio: Fast greedy decoding and Deep reasoning. Deep first tries deterministic, auditable local solvers for the supported arithmetic expressions (English, Roman Urdu and Urdu prefixes), conditional-logic, transitive-deduction, ordering and restricted Python-tracing patterns. Unknown prompts fall back to two-pass model draft/review; the draft remains internal to the endpoint.
- Held-out perplexity and exact-answer reasoning evaluation, multilingual/reasoning/code diagnostics, Python/JSON/JavaScript syntax checks (generated code is never executed), and a local latency/RAM profiler.
- Optional dynamic INT8 quantization for CPU evaluation and profiling.

## 1. Prepare a documented dataset

Use original text or material whose licence explicitly permits your intended training use. Each JSONL record must include non-empty `text`, `source` and `license` fields. The source/licence fields are declarations supplied with the data; this tool cannot independently verify copyright ownership or the truth of a licence claim.

Prepare deterministic, deduplicated, secret-scanned splits. For a production-candidate gate, require at least 10,000 unique records and at least 100 records each for Urdu-script, Roman Urdu and programming code (the current bundled seed does not meet these thresholds):

```bash
cd engine
python -m own_model.prepare_dataset \
  --input own_model/curriculum/multilingual_foundations.jsonl \
  --output data/multilingual-foundations \
  --min-records 10000 \
  --required-language urdu-script \
  --required-language roman-urdu \
  --required-language programming-code \
  --min-language-count 100
```

Inspect `data/multilingual-foundations/dataset-report.json`. Do not train when any required split is empty, the corpus is too small, category coverage is poor, or provenance is uncertain. The bundled project-authored curriculum is a starter corpus, not a large foundation-model dataset.

### Import supported CC BY 4.0 Roman Urdu sentiment sources

The repository includes an offline importer for the two official UCI Roman Urdu sentiment datasets. Download the source archives yourself from the official UCI pages, retain their attribution notices, and run the importer against the local file. The importer does not download or publish source corpora.

For the UCI 20,000-record dataset (text column 0, sentiment column 1; official source: https://archive.ics.uci.edu/dataset/458/roman+urdu+data+set):

```bash
python -m own_model.import_uci_roman_urdu \
  --dataset uci-458 \
  --input /path/to/Roman\ Urdu\ DataSet.csv \
  --output data/uci-roman-urdu.jsonl \
  --report data/uci-roman-urdu-report.json
```

For RUSAD (11,000 records; label column 0, review column 1; official source: https://archive.ics.uci.edu/dataset/854/roman+urdu+sentiment+analysis+dataset+(rusad)):

```bash
python -m own_model.import_uci_roman_urdu \
  --dataset uci-854 \
  --input /path/to/Dataset\ 11000\ Reviews.tsv \
  --output data/uci-rusad.jsonl \
  --report data/uci-rusad-report.json
```

Both official UCI pages declare CC BY 4.0. Keep the creator citations and licence terms with the resulting corpus. These are sentiment-labelled reviews, not general assistant instructions or reasoning examples. Check overlap between sources before combining them and keep the held-out split separate. See [DATASET_SOURCES.md](DATASET_SOURCES.md) for the source/permission register and limitations.

## 2. Train the original V3 model

```bash
python -m own_model.train \
  --data data/multilingual-foundations/train.jsonl \
  --validation-data data/multilingual-foundations/validation.jsonl \
  --output models/my-own-v3 \
  --steps 1000 \
  --batch-size 2 \
  --gradient-accumulation-steps 4 \
  --context 1024 \
  --width 128 \
  --layers 4 \
  --heads 4 \
  --kv-heads 2 \
  --normalization rms_norm \
  --feed-forward-type swiglu \
  --tokenizer-type bpe \
  --tokenizer-merges 1000 \
  --position-encoding rope \
  --dataset-source "Document the actual project dataset and its licence"
```

BPE is trained only from the training split and its exact merge table is saved in the manifest. Keep the same training data, tokenizer and model dimensions when resuming. The trainer refuses a changed training-data hash or tokenizer fingerprint. A legacy V1 checkpoint can be resumed by explicitly choosing its original architecture settings, for example `--position-encoding learned_absolute --kv-heads 4 --normalization pre_layer_norm --feed-forward-type gelu` when it was trained with four attention heads. Legacy V2 checkpoints require their original RoPE/LayerNorm/GELU architecture settings and original head counts.

### Build a reproducible reasoning curriculum

```bash
python -m own_model.reasoning_curriculum \
  --output-dir data/reasoning-curriculum \
  --per-category 100 \
  --seed 20261230
```

This creates 700 task examples across seven categories, split into training, validation and held-out test sets. The generated tasks are intentionally transparent and machine-checkable. They test structured arithmetic, deduction, ordering and code tracing; they do not replace a large human-authored language/reasoning corpus. Keep the benchmark file generated from the held-out test split separate from training.

Run the exact-answer benchmark against a trained checkpoint:

```bash
python -m own_model.benchmark \
  --model-dir models/my-own-v3 \
  --tasks data/reasoning-curriculum/reasoning-benchmark.jsonl \
  --max-new-tokens 64 \
  --output models/my-own-v3/deep-reasoning-benchmark.json
```

The model benchmark only awards an exact-answer pass when the model's completion contains a matching final answer. A prompt echo or a marker copied from the prompt cannot pass. A high score on generated templates still does not prove broad reasoning intelligence.

Evaluate the deterministic Deep-mode tools separately against the held-out split:

```bash
python -m own_model.benchmark_reasoning_tools \
  --tasks data/reasoning-curriculum/reasoning-benchmark.jsonl \
  --output models/my-own-v3/reasoning-tools-benchmark.json \
  --require-exact
```

This report measures task coverage and exact answers from narrow local algorithms. It must never be combined with the model-only reasoning score or presented as evidence that the Transformer learned those abilities.

## 3. Evaluate on untouched test data

```bash
python -m own_model.evaluate \
  --model-dir models/my-own-v3 \
  --data data/multilingual-foundations/test.jsonl \
  --device cpu \
  --output models/my-own-v3/heldout-evaluation.json
```

For optional dynamic INT8 CPU inference:

```bash
python -m own_model.evaluate \
  --model-dir models/my-own-v3 \
  --data data/multilingual-foundations/test.jsonl \
  --device cpu --quantize-cpu
```

Run multilingual, reasoning and code diagnostics separately:

```bash
python -m own_model.benchmark \
  --model-dir models/my-own-v3 \
  --tasks own_model/benchmarks/multilingual_reasoning.jsonl \
  --max-new-tokens 128 \
  --output models/my-own-v3/multilingual-reasoning-benchmark.json
```

The bundled suite checks English, Urdu, Roman Urdu, simple reasoning and code formatting. Marker matching is only a diagnostic proxy: passing it is not proof of semantic understanding, correct reasoning or professional coding ability. For acceptance, add independently written held-out questions that the model has never seen in training, inspect outputs, and run relevant platform test suites separately.

## 4. Profile local offline inference

```bash
python -m own_model.profile_inference \
  --model-dir models/my-own-v3 \
  --device cpu \
  --new-tokens 64 \
  --iterations 3 \
  --output models/my-own-v3/local-profile.json
```

For CPU INT8 profiling, add `--quantize-cpu`. Latency and peak memory depend on the actual device, PyTorch build, prompt length, context, model dimensions and thermal conditions. Run the profiler on the target Android device before making an Android performance claim. The GitHub CPU runner is not a substitute for the user's phone.

## 5. Connect to the Studio

From the `engine` directory:

```bash
OWN_MODEL_HOME=./models/my-own-v3 uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In the existing Studio, set the local engine URL to `http://127.0.0.1:8000` and connect. The Studio now offers two modes for the original model:

- **Fast:** one-pass greedy decoding; lowest extra inference cost.
- **Deep:** two-pass draft and review. The first draft is kept out of the API response; the second pass checks the proposed answer and returns a reviewed response.

The model fallback's second pass is not a formal theorem prover or external fact checker. It can still repeat an error, especially when the checkpoint is weak or the task is outside its training distribution. Tool verification only applies to the explicitly recognized task patterns; all other prompts remain model-generated and need review. No model inference is sent to a third-party cloud service.

## Completion and quality gates

A successful software CI run proves only that code and smoke tests pass. The GitHub smoke workflow uses a tiny workflow-authored synthetic corpus to test training, BPE save/load, KV-cache, checkpoint resume, held-out evaluation and benchmark execution. It does not create a useful foundation model.

Phase 1 must not be called fully complete until all of the following are independently evidenced:

1. A sufficiently large, legally usable, balanced multilingual and code corpus with reviewed provenance.
2. Training at scale on suitable hardware, with validation loss and training stability reported.
3. Held-out reasoning, language-understanding, coding and long-context benchmarks meeting predeclared pass thresholds.
4. Repeated independent verification on fresh, non-overlapping task sets.
5. Measured target-device offline latency, peak RAM and quantized-model quality.

V3 GQA reduces cached key/value heads compared with full multi-head attention; RMSNorm and SwiGLU provide modern normalization and feed-forward blocks. RoPE removes the learned-position table limit, but it does not guarantee that a model trained on short sequences understands long documents. Long-context quality must be trained and measured at the lengths being claimed. Checkpoint integrity hashes do not measure model intelligence.
