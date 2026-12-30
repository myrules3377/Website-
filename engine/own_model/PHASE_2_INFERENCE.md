# Phase 2 — Original-model inference runtime

**Scope:** Load the project's own Run #59 checkpoint bundles, verify their integrity, reconstruct the matching architecture/tokenizer, and execute bounded local text generation on CPU (or CUDA when available).

## Implemented

- Added `own_model.inference_cli`, a command-line smoke runner for the existing `own_model.inference` runtime.
- The runner performs the full checkpoint audit before inference, then loads only the checkpoint identified by the model manifest.
- Model weights are loaded with PyTorch `weights_only=True` in the underlying loader and strict architecture/state-dictionary compatibility is checked by the audit.
- Uses the paired project-owned byte-BPE tokenizer; no third-party pretrained model, cloud inference API, or external model download is introduced.
- Deterministic greedy decoding is used for repeatable smoke tests.
- Tests cover real model loading, repeatable generation, bounded output, CLI metadata, and rejection of a tampered checkpoint.
- GitHub Actions downloads the original Run #59 artifact and runs the CLI against both original checkpoint passes.

## How to run locally

From the repository's `engine` directory, install the project training dependency and run:

```bash
python -m pip install -r requirements-training.txt
PYTHONPATH=. python -m own_model.inference_cli \
  --model-dir /path/to/pass-1 \
  --prompt "Write a Python function that adds two numbers." \
  --max-new-tokens 8
```

Use `--device cuda` only when a compatible CUDA device and PyTorch build are available. CPU is the default.

## Acceptance checks

- [x] Original checkpoint audit is a prerequisite to inference.
- [x] Manifest, checkpoint hash, tokenizer fingerprint, vocabulary, and architecture must match.
- [x] Strict model state loading is performed by the audit and runtime.
- [x] Greedy generation is deterministic for a fixed prompt/checkpoint.
- [x] Generation is bounded by an explicit token limit.
- [x] Tampered checkpoint is rejected.
- [x] Both original checkpoint bundles are included in CI inference smoke tests.
- [x] Frontend typecheck, tests, and production build remain in CI.

## Important limits — not a production coding model yet

The model is still the small 141,056-parameter checkpoint described in the Phase 1 report, trained from random initialization. Its prior coding diagnostic was 0/5 on each pass, and generated code was not executed in that benchmark. A successful inference smoke test proves that the model can load and emit tokens; it does **not** prove useful coding ability, correctness, long-context generation, or acceptable phone performance.

This phase adds a reproducible Python reference inference runtime for testing. It does **not** connect PyTorch to GitHub Pages, implement browser-side inference, add a ZIP upload control, or enable arbitrary AI code generation in the website. The site remains browser-only and offline-first; the next phase must address the device/browser runtime and model-package workflow without adding a server or external AI service.

## Final verification

- GitHub Actions Run #570: https://github.com/myrules3377/Website-/actions/runs/52735271896 — SUCCESS.
- Both original Run #59 checkpoint bundles passed the full 16-check audit with zero errors.
- Inference unit/integration tests: 5 passed.
- Actual checkpoint inference: Pass 1 PASS; Pass 2 PASS (both generated bounded output using the original model weights and paired tokenizer).
- Frontend typecheck/tests/build: both verification passes PASS.

**Phase 2 status: COMPLETE** for the verified Python reference inference runtime. This completion does not mean the model is a capable coding assistant or that it is integrated into the GitHub Pages website; those remain separate future milestones.
