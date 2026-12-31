# Phase 6 — Multi-file project generation and long-code validation

## Status

**BLOCKED — not accepted and not complete.** Training, checkpoint lineage, frontend/backend checks, and model export have passed on the previous run, but both actual-checkpoint acceptance tests failed. The latest selected model has 823,296 parameters, width 128, four layers, 40,000 optimizer steps, and validation loss 0.6025. It generated only 12 tokens for the multi-file JSON task and only 18 substantive lines for the long-code task. The acceptance evaluator is being hardened and the next training recipe is being strengthened; completion still requires both real-model tests to pass.

## Scope (exactly two new acceptance tests)

1. **Multi-file project generation and debugging.** Given an independently authored project specification, the owned model must create a coherent project with multiple related files, detect deliberately introduced defects, repair them, and pass the project's executable tests and static checks. The evaluator must verify file paths, imports/references, cross-file behavior, and test results. A deterministic scaffold or hard-coded fixture must never count as model success.
2. **Long-code generation.** Given an independently authored specification, the owned model must generate more than 5,000 substantive code lines. The evaluator must count substantive lines (excluding blank lines, comments, and delimiter-only lines), verify that the output is not padded with repeated filler, and run language-appropriate syntax, dependency/reference, and test checks. A line count by itself is not a pass.

Phase 5's five-task and four-task semantic acceptance gates must remain unchanged and continue to run.

## Initial repository audit

- The existing Studio has a project workspace, file list, ZIP export, local diagnostics, deterministic template generators, and a separate owned-model draft action.
- The deterministic project generators are scaffolds. They cannot be used as evidence that the Transformer generated a project.
- The current own-model task prompt includes only a short excerpt from the active file and explicitly asks for a concise draft. It does not provide a complete project manifest or a structured multi-file protocol.
- The browser model runtime enforces a per-request generation-token limit. The current UI offers only 16, 32, or 64 tokens. Therefore, a 5,000-line output cannot be assumed to fit in one request; a bounded continuation/file protocol is required.
- Existing project diagnostics are lightweight static checks. They are not a language compiler, dependency resolver, or project test runner.
- Existing Phase 5 benchmarks cover fixed, small Python/JavaScript/HTML/CSS tasks. They do not validate multi-file projects or long-code generation.

## Implementation requirements

- Preserve offline-only inference in the existing website. Do not add a hosted AI API, third-party model, cloud inference, or local HTTP server.
- Add a structured generation protocol with explicit file boundaries, safe relative paths, bounded chunk sizes, create/append/replace actions, continuation state, bounded format retries, and deterministic termination/error handling. Multi-file generation must feed structural diagnostics back to the model for bounded repair attempts.
- Preserve existing files unless the user explicitly requests replacement. Never silently overwrite source files.
- Lock workspace create/switch/close and file-add actions while model generation is active; capture the starting workspace and prompt, and discard any stale result if the workspace identity changes.
- Keep generation isolated per workspace and reject stale/cross-workspace results.
- Enforce existing project export limits and reject duplicate or unsafe paths.
- Add robust project-level diagnostics and execution-backed tests where a safe local runner exists. Never execute untrusted generated code in the main browser page or claim that a lightweight parser is a security sandbox.
- Track substantive line counts from actual generated file contents and record hashes for the final artifact.
- Use held-out task specifications that are not included in training data. Keep training, validation, and acceptance-test data separated.
- Do not promote or bundle a checkpoint unless both Phase 6 tests pass on the actual checkpoint and all existing Phase 5 gates remain green.

## Known technical risks / blockers

- The selected checkpoint from the latest completed run has 823,296 parameters (width 128, four layers), 40,000 recorded optimizer steps, and validation loss 0.6025. Its manifest's `training_origin: random_initialization` records how training began; it does not by itself prove that no optimizer training occurred. The Phase 6 diagnostic generated only 12 tokens for the multi-file JSON task and 18 substantive lines for the long-code task, with a Python syntax error. These are direct capability failures, not merely warning signals.
- The checkpoint context window and 256-token maximum request cap create a substantial orchestration burden for large projects. The continuation protocol must be measured; it must not pretend the model can reliably maintain thousands of lines of global context.
- GitHub-hosted CI can validate the browser and CPU workflow, but cannot prove performance on the user's Android device.
- GitHub Pages is static hosting. All inference must remain in the supported browser runtime.

## Latest acceptance harness work

- Added `engine/own_model/phase6_acceptance.py` to run both Phase 6 tasks against one integrity-audited, selected checkpoint. It records checkpoint identity, model token counts, timings, generated file hashes, substantive-line counts, duplicate-line ratio, syntax findings, and separate machine-readable reports.
- The evaluator does not use mocked model outputs or deterministic fallback content. Its multi-file path now asks the selected model to generate two Python files, introduces a controlled defect, asks the same model to repair it, checks required semantic assertions, and runs the generated tests in Docker with `--network none`, a non-root UID, read-only project mount, dropped capabilities, no-new-privileges, and memory/CPU/PID limits. This is defense-in-depth, not an absolute security guarantee.
- The revised long-code path now uses bounded continuation with up to 512 chunks, checks substantive lines, duplicate-line ratio, Python syntax, standard-library/local dependency resolution, and constrained no-network execution requiring a zero-argument `main()` self-check.
- CI now treats both real-checkpoint Phase 6 tests as mandatory gates and uploads machine-readable acceptance reports even when a gate fails. The selected model is also bundled into a separate website build check so the build contains `public/models/own-model.zip` with a verified weights hash.
- **Remaining blockers:** verify Docker sandbox execution on GitHub-hosted runners; complete long-code generation, dependency checks, and execution-backed tests; run both tests until they have definitive pass/fail reports; and improve/retrain the current weak checkpoint if it cannot satisfy the tasks. The prior one-token smoke output remains a serious capability warning.

## Latest remediation work on `phase-6/acceptance-hardening-and-model-retrain`

- Added a project-authored Phase 6 SFT curriculum with 144 distinct examples covering structured multi-file JSON output, debugging, and code continuation. Its report explicitly records that held-out acceptance tasks are excluded; it is not represented as a large external dataset.
- Added a pinned MBPP importer for only the official training task IDs 601–974 (expected 374 examples), under CC BY 4.0 with attribution and source/output SHA-256 reporting. Official validation, test, and prompting IDs are excluded from training. The actual accepted count must be confirmed by the next workflow report.
- Increased the next sequential training recipe from width 128 / 4 heads / 500 BPE merges to width 192 / 6 heads / 1,000 BPE merges, preserving four layers, the single-model sequential checkpoint lineage, 20,000 + 20,000 optimizer steps, and the existing Phase 5 gates. This is a capacity increase, not a guarantee of capability.
- Added a dependency resolver that permits Python standard-library and generated-project-local imports only, plus a Docker execution harness with no network, non-root identity, read-only source mount, dropped capabilities, and resource limits.
- Replaced the non-gating 8-chunk diagnostic with mandatory CI acceptance gates using up to 512 bounded chunks. The long-code report now requires more than 5,000 substantive lines, valid syntax, resolved dependencies, and a successful sandboxed `main()` execution.
- Added a CI website build that copies the selected model artifact into `public/models/own-model.zip`, runs frontend checks, builds the site, and verifies the bundled weight hash.
- Changed Pages deployment to run only after the `Studio CI + Phase 6 Verification` workflow succeeds and to deploy the exact model artifact selected by that successful CI run.

These changes are implementation work only. The larger checkpoint has not yet been trained or evaluated on this branch. The current accepted model remains blocked by the failed multi-file and long-code results. A GitHub Actions browser build cannot certify performance on the user's physical Android device; that final device check remains a separate required verification.

## Acceptance evidence required

- One machine-readable checkpoint-selection report, one inference report, and machine-readable reports for each of the two Phase 6 tests.
- Multi-file report: generated file manifest, hashes, cross-file checks, defect/repair trace, test command outputs, and final pass/fail.
- Long-code report: per-file substantive line counts, total count greater than 5,000, duplicate/filler analysis, syntax/dependency checks, test outputs, and final pass/fail.
- Full frontend typecheck, unit tests, production build, and backend pytest suite.
- A second-pass review of every changed file and workflow; no skipped or softened gates.
- Final branch integration and deployment verification before Phase 6 is called complete.

## Initial audit conclusion

Phase 6 is authorized and its work branch has been created from the Phase 5 verification head. The first structured chunk-generation path, explicit file replacement, bounded format retries, structural-diagnostic repair loop, static validator, checkpoint selector, and workspace-generation lock/stale-result guard have been added to the branch. The historical Run #59 artifact contains two independently initialized training outputs (different checkpoint hashes), so those historical files are not two snapshots of one model. Phase 6 CI selects exactly one of them by held-out completion cross-entropy and uses only that one checkpoint for its smoke inference. Separately, the curriculum-training workflow has now been changed so future approved runs train one continuous model: checkpoint 1 is trained from initialization, checkpoint 2 resumes from checkpoint 1 with optimizer/RNG state, and the manifest records the parent checkpoint SHA-256. The Pages deployment workflow now refuses to bundle snapshots unless that lineage is verified. The new remediation branch now triggers a fresh sequential training run using a 192-width, four-layer, six-head model, 1,000 BPE merges, and 144 additional project-authored SFT records for multi-file output, debugging, and continuation. This new checkpoint has not yet been accepted; the existing Phase 5 gates remain mandatory. The latest completed Phase 6 CI run had frontend checks twice, backend pytest twice, static validator checks, checkpoint integrity audit, sequential lineage verification, model export, and inference smoke test all pass. However, the actual acceptance diagnostic failed: multi-file generation stopped after 12 tokens with invalid JSON; long-code generation produced 18 substantive lines and invalid Python syntax. Those failures block Phase 6. The next branch adds mandatory acceptance gates and a larger training recipe, but it must be trained and proven before acceptance. The workspace isolation fix remains part of the Phase 6 implementation; its historical commit is `10591021de9050e978df816da9de93057a8f6948`. No Phase 6 acceptance result is claimed at this stage.


## Physical Android offline verification (required after a successful CI build)

1. Open the deployed HTTPS GitHub Pages site once while connected to the internet so the model ZIP can be cached.
2. Wait until the Studio reports that the built-in model is loaded and its SHA-256 check passes.
3. Close the browser tab, disable mobile data and Wi-Fi, then reopen the site.
4. Confirm the built-in model loads from browser cache without a network request.
5. Generate a small new Python/JavaScript project, then save and preview it. Confirm the output is from the selected local model, not a deterministic template.
6. Record device model, browser version, load time, prompt, generated-token count, elapsed time, memory behaviour, and any errors. Do not report this device gate as passed until those observations are collected.
