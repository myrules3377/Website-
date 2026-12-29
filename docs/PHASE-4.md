# Phase 4 — Original Model Integration + Final Studio

## Phase 4 scope
1. Connect the studio to the project's own model runtime; do not silently substitute hosted AI APIs or third-party pretrained weights.
2. Restore the reviewed Phase 2 project-generation and editing workflow after the Phase 3 requirements interview.
3. Keep project ZIP export, local persistence, safe file-path validation, and explicit user review before saving.
4. Add honest runtime readiness diagnostics and validate model provenance before reporting the original model as ready.
5. Run two complete verification passes after fixes: frontend typecheck/tests/build and backend pytest, followed by Android/mobile runtime checks where a device runtime is available.

## Work started
- Added `GET /runtime/status` to distinguish the local engine, a compatible inference server, and a verified own-model directory.
- The endpoint only reports the own model as ready when `models/own-model/model-manifest.json` (or configured `OWN_MODEL_HOME`) declares `training_origin: random_initialization`, includes an architecture name, and at least one supported weights file exists.
- A generic OpenAI-compatible local server is explicitly not treated as proof of original-model readiness.
- Added backend tests for missing model assets and the model-provenance readiness gate.

## Required own-model artifact contract
The model directory must contain:
- `model-manifest.json` with architecture, tokenizer/version, training origin, training configuration, and artifact metadata.
- Actual trained weights (not placeholder files).
- Tokenizer assets and inference configuration compatible with the runtime.
- A documented reproducible training/checkpoint process.

## Honest current boundary
The repository currently has no original model architecture, tokenizer, trained weights, or training engine. This phase therefore begins with integration contracts and truthful diagnostics; it cannot claim original-model inference until real artifacts and a compatible runtime are implemented and tested. GitHub Pages is only the frontend host and cannot run persistent model inference.
