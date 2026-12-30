# Phase 3 — Offline browser model package and runtime

**Goal:** Convert only the project's own integrity-audited checkpoint into a portable ZIP, import it from device storage, verify every package boundary, and run local inference in the existing GitHub Pages Studio without a server or online AI API.

## Implemented

- Added `own_model.export_browser`: verifies the original checkpoint bundle first, then exports the V3 RoPE/GQA/RMSNorm/SwiGLU checkpoint into `model-manifest.json` plus little-endian float32 `weights.bin`.
- The package contains the exact tokenizer merge table, architecture config, checkpoint hash, weights hash, tensor shapes/offsets, and tied output-embedding alias. Duplicate tied weights are not exported twice.
- Added a browser-side, architecture-specific Float32 CPU inference runtime for the verified V3 architecture. It implements byte-BPE encoding/decoding, RoPE, grouped-query causal attention, RMSNorm, SwiGLU, tied embeddings, and bounded greedy generation.
- Added strict ZIP size, format, architecture, tokenizer merge, tensor name/shape/range, finite weight, and SHA-256 checks before the model can be used.
- Added Studio controls to import the user's own model ZIP from Android Files or desktop storage, show verification status, select a 16/32/64-token bound, run inference locally, and save raw output into `model-output.md`.
- The existing deterministic browser website templates remain separate and are never mislabeled as trained-model output.
- CI tests the browser runtime, exports both original Run #59 checkpoints, and uploads portable ZIP packages as a GitHub Actions artifact.

## Export a package locally

From the repository's `engine` directory:

```bash
python -m pip install -r requirements-training.txt
PYTHONPATH=. python -m own_model.export_browser \
  --model-dir /path/to/pass-1 \
  --output ./own-model-pass-1.zip
```

Only the exact audited V3 architecture is supported by this browser adapter. Other model architectures are rejected instead of guessed or silently converted.

## Use it in the Studio

1. Download the `own-model-browser-packages` artifact from the Phase 3 GitHub Actions run and extract one ZIP if GitHub downloaded an outer artifact archive.
2. Open the existing Studio on GitHub Pages, then choose **Own model ZIP** and select `own-model-pass-1.zip` from device storage.
3. Wait for SHA-256, architecture, tokenizer, tensor-shape and package validation to pass.
4. Enter a short prompt, choose 16, 32 or 64 output tokens, then press **Generate with my model**.
5. Raw output is saved as `model-output.md` in the current workspace and can be edited or exported with the existing project ZIP control.

After the Studio assets and model ZIP have been loaded once, inference itself runs locally in the browser with no server, no network inference request and no third-party model. The model ZIP can be transferred from phone to PC using ordinary file sharing or a cable.

## Verification scope and limitations

- Browser runtime currently supports one explicitly implemented architecture: `small-causal-transformer-v3-rope-gqa-rmsnorm-swiglu`.
- Inference uses JavaScript Float32 CPU execution. It does not yet use WebGPU, WASM SIMD, a worker thread, or phone-specific acceleration.
- The model is only 141,056 unique parameters and was trained from random initialization. Its earlier coding benchmark was 0/5 for both training passes. Successful execution does not make it a useful coding assistant; outputs may be incoherent and must be reviewed.
- Generation is greedy and capped at 64 new tokens per request. Context is bounded by the checkpoint's configured context length.
- This phase does not add Android/Flutter compilation, a desktop emulator, or a remote backend.
- Model package ZIPs are exported by CI as a convenience; their availability expires with the Actions artifact retention period. Keep a personal copy of the ZIP.

## Acceptance checks

- [x] Export refuses checkpoint bundles that fail the original audit.
- [x] Export refuses unsupported architecture/configuration.
- [x] Portable ZIP includes manifest and binary weights with hashes.
- [x] Browser import validates archive, SHA-256, architecture, tokenizer, tensor shapes and byte ranges.
- [x] Browser inference produces deterministic greedy tokens from the loaded model.
- [x] Studio exposes model import, status, bounded generation, and output file creation.
- [x] CI runs runtime tests and exports both original checkpoints.
- [x] Final GitHub Actions verification completed successfully.

## Final verification

- GitHub Actions Run #584: https://github.com/myrules3377/Website-/actions/runs/52736911578 — **SUCCESS**.
- Frontend verification pass 1: typecheck, Vitest suite and production build — PASS.
- Frontend verification pass 2: typecheck, Vitest suite and production build — PASS.
- Python checkpoint/inference/export tests: **7 passed**.
- Both original Run #59 checkpoints: integrity audit passed with zero errors.
- Both original checkpoints exported successfully to browser packages.
- Actual checkpoint inference smoke tests: Pass 1 PASS; Pass 2 PASS.
- Portable package artifact: `own-model-browser-packages`, 1,053,480 bytes, available until 2027-01-29: https://github.com/myrules3377/Website-/actions/runs/52736911578

**Phase 3 status: COMPLETE** for the tested offline browser import and Float32 CPU inference workflow. This does not mean the underlying random-initialized model is a reliable coding assistant or that it has been optimized for mobile acceleration.
