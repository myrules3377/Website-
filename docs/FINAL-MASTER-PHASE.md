# FINAL MASTER PHASE — Original AI Model + Complete AI Code Studio

**Status:** Partially implemented; not complete. The repository now contains the scratch Transformer baseline, byte tokenizer, starter training CLI, hash-verified checkpoint loader, bounded owned-model inference API, CPU smoke-training workflow, uploaded experiment artifact, and a measured experiment report. Frontend/backend CI and the Pages deployment have passed on earlier commits. These foundations do not satisfy the final release gates below.

## Verified implementation snapshot

Implemented in the repository:
- Randomly initialized compact causal Transformer and lossless UTF-8 byte tokenizer.
- Starter JSONL training CLI and checkpoint/manifest generation with SHA-256.
- Hash/provenance-checked checkpoint loading and bounded CPU text-generation API.
- Deterministic CPU smoke experiment with checkpoint upload; see [measured experiment report](OWN-MODEL-EXPERIMENT-REPORT.md).
- FastAPI project workspace, multi-file generation adapter, file validation, review-before-save, ZIP export, and frontend IDE.
- GitHub Actions frontend/backend CI and website deployment workflows.

Still not complete or not verified:
- A sizeable, legally sourced and curated coding dataset with licence/provenance records.
- A train/validation/test pipeline, meaningful held-out benchmarks, instruction tuning, and quality acceptance thresholds.
- Useful coding-model weights; the only measured checkpoint is a tiny 12-step synthetic smoke model.
- Wiring the owned model into the multi-file coding-agent workflow as its primary model.
- Public authenticated online model hosting, model serving capacity, and production monitoring.
- Android native offline runtime, quantization, and on-device performance validation.
- Sandboxed execution of generated projects and automatic test/repair loop.
- Two full final release verification passes across website, backend, model, online service, Android runtime, and packaging.

GitHub Pages serves the static website only; it cannot host the inference process or model weights. Any external GPU, persistent model hosting, or device-specific verification must be provisioned and measured before claiming completion.


This single final phase consolidates the remaining model, runtime, website integration, and product-delivery work. Earlier phase documents remain historical records of work already attempted; this document is the final acceptance contract.

## 1. Product outcome

Deliver one mobile-first AI Code Studio connected to the project's own original coding model. The user can describe a software project in Roman Urdu, English, Urdu script, or mixed language; the system interviews for essential missing requirements, creates a complete multi-file project, checks it, helps repair errors, and exports a reproducible ZIP.

The model must be genuinely trained from this project's declared random initialization. A third-party pretrained model or hosted AI API must never be silently presented as the project's own model.

## 2. Original model foundation

Implement and document:
- A compact decoder-only language-model architecture suitable for low-resource experiments, with configurable model sizes.
- A tokenizer and vocabulary that preserve code tokens, filenames, identifiers, punctuation, English, Urdu script, and Roman Urdu patterns.
- Reproducible random initialization, training loop, optimizer/scheduler configuration, checkpoint save/resume, validation, and inference.
- Training manifests that record architecture, tokenizer version, dataset provenance/licences, hyperparameters, code revision, and checkpoint hashes.
- Deterministic smoke tests using tiny synthetic data before any expensive training run.
- Checkpoint conversion and export tools, with format/version compatibility checks.

A small model trained from scratch is an educational and practical starting point, not a guarantee of commercial-grade coding ability. Scale must be selected from measured compute, memory, data quality, and evaluation results.

## 3. Training data and data governance

Use:
- User-created coding examples and instruction/response pairs.
- Public coding datasets only where the licence and permitted use are documented and compatible.
- Curated documentation/examples whose reuse terms are recorded.

Build dataset download/import, filtering, deduplication, secret/credential scanning, licence metadata, train/validation/test separation, language tagging, and dataset reports. Do not include private repositories, leaked credentials, personal data, or data with unclear reuse rights. Keep test sets isolated from training.

## 4. Multilingual and coding competence

Support Roman Urdu, English, Urdu script, and mixed-language prompts without requiring a language switch. Preserve programming syntax and canonical technical identifiers.

Target language and ecosystem coverage:
- C, C++, Python, Java, Kotlin, JavaScript, TypeScript, HTML, CSS, SQL, and Dart/Flutter.
- Common frameworks and libraries such as React, FastAPI, NumPy, Pandas, TensorFlow, PyTorch, Android Jetpack Compose, and relevant standard libraries.

Library support means the model can select and write code for documented APIs. It does not mean every library is built into the model or installed automatically. Add a version-aware documentation/knowledge retrieval layer for current library APIs, with source/version attribution and dependency compatibility checks.

## 5. Coding-agent workflow

Implement a controlled workflow:
1. Understand the request and detect language mix.
2. Ask concise clarification questions only for requirements that materially affect the project.
3. Produce a structured requirements record and project plan.
4. Create a file manifest and generate complete multi-file source, tests, assets/references, dependencies, and configuration.
5. Explain, inspect, refactor, and debug existing projects using their relevant file context.
6. Run permitted formatters, static analysis, and tests in an isolated workspace.
7. Summarize real test results and propose/apply bounded fixes.
8. Require user review before saving or applying consequential changes.
9. Export a clean ZIP with source, README, build instructions, and dependency lock/configuration files where appropriate.

Never claim code passed tests unless the tests actually ran and passed. Never claim an APK/AAB, EXE, or deployment artifact exists until a real build/deployment produced and verified it.

## 6. Safe execution and project workspace

- Enforce workspace-root path containment, file-count and size limits, archive path validation, and secret redaction.
- Execute generated code only in a disposable, restricted sandbox with time, memory, network, and process limits.
- Network access from generated code is disabled by default and requires explicit policy approval.
- Do not expose host files, credentials, tokens, or unrestricted shell access to generated projects.
- Keep generated output reviewable; no automatic destructive actions.
- Provide project create/list/open/save/reload, file editing, history or recoverable snapshots, and clean ZIP export.

## 7. Online model service

Build a real inference service for the project's own trained model:
- Versioned API for health, model status, tokenization/inference, cancellation, and bounded generation.
- Model loading, batching where supported, request queueing, concurrency limits, timeouts, and resource monitoring.
- Authentication for private endpoints, rate limits, request-size limits, secure secret storage, TLS at the deployment edge, and audit-safe logs.
- Model/version metadata and clear error messages.
- Deployable server configuration and documented GPU/CPU requirements, costs, and operational limits.

GitHub Pages remains the static website host; it is not the model inference server. The online model needs a separately deployed compute service. Do not put private API keys in frontend code or the public repository.

## 8. Android offline model

Deliver an Android-compatible inference path for a genuinely trained and converted project model:
- Quantization options such as INT8/INT4 only where supported and quality-tested.
- Runtime compatibility checks for Android ABI, CPU instructions, RAM, storage, and supported operators.
- Model download/import, integrity verification, version management, storage-space checks, and safe cancellation.
- Offline chat/coding for the capabilities the mobile model can actually handle.
- Clear low-memory and unsupported-device fallbacks; no false promise that every model size will run on every phone.

The online and offline runtimes may use different model sizes, but both must report their exact model identity and version. The online service must not secretly substitute an unrelated hosted model.

## 9. Website integration and user experience

Connect the VIP black/gold Studio website to:
- The online inference service when authenticated and reachable.
- The Android/local offline runtime when installed and available.
- A visible runtime status showing online/offline, exact model name/version, readiness, and errors.
- Automatic or user-controlled fallback between online and offline modes, with clear notice of which model handled the request.
- Project interview, file explorer/editor, generation progress, cancellation, test report, and ZIP download.
- Responsive mobile layout, accessible controls, and understandable Roman Urdu/English/Urdu labels.

A static GitHub Pages page cannot itself run a private model process. The website must connect through a properly deployed HTTPS API or a supported Android-local/native bridge.

## 10. Quality gates and evaluation

Create repeatable evaluation sets for:
- Roman Urdu, English, Urdu script, and mixed-language understanding.
- Code completion and multi-file project generation.
- C/C++/Python and selected framework/library tasks.
- Dependency/version correctness, syntax validity, build/test success, instruction adherence, and unsupported-claim rate.
- Debugging and repair tasks with hidden held-out tests.

Track metrics and compare checkpoints. A model is not accepted merely because training loss decreases. Set minimum thresholds from baseline experiments and publish the measured results, limitations, and known failures.

## 11. Verification and release

Run two full verification passes after the final fixes:
- Frontend: install, typecheck, unit tests, production build, and mobile responsive smoke checks.
- Backend: Python tests, API contract tests, model readiness/provenance tests, security/path tests, and service startup/health checks.
- Model: tokenizer tests, tiny-data training smoke test, checkpoint save/resume, inference test, held-out evaluation, and quantized-runtime comparison.
- Integration: website-to-online API and Android-offline runtime checks where the actual environments are available.
- Packaging: inspect ZIP contents, exclude secrets/cache, and verify reproducible instructions.

Record commands, environment, outputs, and limitations. If a physical Android device, suitable GPU, credentials, or paid compute is unavailable, mark that specific gate **not verified** rather than pretending it passed.

## 12. Completion definition

The final phase is complete only when:
- Original architecture, tokenizer, training pipeline, and actual trained weights exist.
- Dataset provenance and model manifest are complete.
- Held-out evaluations meet published acceptance thresholds.
- Online inference runs the verified project model.
- Android offline inference runs a verified compatible project-model build.
- Website status and online/offline switching identify the actual runtime.
- Multi-file generation, review, testing, repair workflow, and ZIP export pass integration tests.
- Two full verification passes pass, with evidence recorded.

If compute or device constraints prevent training or deployment, deliver the implemented, tested infrastructure and clearly identify the remaining external resource gate. Do not label the model trained, production-ready, or complete until the completion definition above is satisfied.

## 13. Resource reality

Training from scratch still requires suitable compute, time, and enough legally usable high-quality data. Android is the target for offline inference, not a realistic primary environment for training a capable coding model. Start with a small reproducible experiment, measure it, then scale only when resources justify it. No fixed parameter count, model size, or performance level is guaranteed in advance.


## Latest automated evidence

- [Two-pass frontend/backend CI](https://github.com/myrules3377/Website-/actions/runs/52563465207): passed both verification passes.
- [Two-pass scratch-model training/inference](https://github.com/myrules3377/Website-/actions/runs/52563465157): passed both smoke passes and uploaded both checkpoints/manifests.
- [Studio website deployment](https://github.com/myrules3377/Website-/actions/runs/52563465201): build and deployment passed.
- [GitHub Pages preview](https://github.com/myrules3377/Website-/actions/runs/52563465108): completed successfully.

These results verify the current code paths and repeatability. They do not satisfy the model quality, online service, Android runtime, or sandboxed execution gates.
