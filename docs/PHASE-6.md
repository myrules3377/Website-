# Phase 6 — Multi-file project generation and long-code validation

## Status

**IN PROGRESS — not accepted and not complete.** Safe static project validation, a single-checkpoint selection step, and CI smoke coverage have been added; actual-checkpoint acceptance remains pending. A green unit-test suite alone is not sufficient: both tests must run against the one selected owned-model checkpoint and produce inspectable artifacts.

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

- The selected model has 141,056 parameters and 6,000 recorded optimizer steps. Its manifest's `training_origin: random_initialization` records how training began; it does not by itself prove that no optimizer training occurred. The earlier Run #59 diagnostic reported 7/70 exact answers (10%) on its separate reasoning benchmark for candidate pass 2. The Phase 6 CI inference smoke test completed but generated only 1 token from a 64-token allowance. These are warning signals, not evidence that the model can perform the required coding tasks.
- The checkpoint context window and 256-token maximum request cap create a substantial orchestration burden for large projects. The continuation protocol must be measured; it must not pretend the model can reliably maintain thousands of lines of global context.
- GitHub-hosted CI can validate the browser and CPU workflow, but cannot prove performance on the user's Android device.
- GitHub Pages is static hosting. All inference must remain in the supported browser runtime.

## Latest acceptance harness work

- Added `engine/own_model/phase6_acceptance.py` to run both Phase 6 tasks against one integrity-audited, selected checkpoint. It records checkpoint identity, model token counts, timings, generated file hashes, substantive-line counts, duplicate-line ratio, syntax findings, and separate machine-readable reports.
- The evaluator does not use mocked model outputs or deterministic fallback content. Its multi-file path now asks the selected model to generate two Python files, introduces a controlled defect, asks the same model to repair it, checks required semantic assertions, and runs the generated tests in Docker with `--network none`, a non-root UID, read-only project mount, dropped capabilities, no-new-privileges, and memory/CPU/PID limits. This is defense-in-depth, not an absolute security guarantee.
- The long-code path still has a configurable chunk cap (CI diagnostic currently uses 8 chunks), counts substantive lines, checks duplicate-line ratio and Python syntax, but does not yet produce the required >5,000-line result or run generated long-code dependency/execution tests.
- CI checks evaluator syntax/CLI and runs both diagnostics against the selected checkpoint. The diagnostic step is explicitly non-gating and its JSON reports are uploaded; a diagnostic result is not an acceptance pass.
- **Remaining blockers:** verify Docker sandbox execution on GitHub-hosted runners; complete long-code generation, dependency checks, and execution-backed tests; run both tests until they have definitive pass/fail reports; and improve/retrain the current weak checkpoint if it cannot satisfy the tasks. The prior one-token smoke output remains a serious capability warning.

## Acceptance evidence required

- One machine-readable checkpoint-selection report, one inference report, and machine-readable reports for each of the two Phase 6 tests.
- Multi-file report: generated file manifest, hashes, cross-file checks, defect/repair trace, test command outputs, and final pass/fail.
- Long-code report: per-file substantive line counts, total count greater than 5,000, duplicate/filler analysis, syntax/dependency checks, test outputs, and final pass/fail.
- Full frontend typecheck, unit tests, production build, and backend pytest suite.
- A second-pass review of every changed file and workflow; no skipped or softened gates.
- Final branch integration and deployment verification before Phase 6 is called complete.

## Initial audit conclusion

Phase 6 is authorized and its work branch has been created from the Phase 5 verification head. The first structured chunk-generation path, explicit file replacement, bounded format retries, structural-diagnostic repair loop, static validator, checkpoint selector, and workspace-generation lock/stale-result guard have been added to the branch. The historical Run #59 artifact contains two independently initialized training outputs (different checkpoint hashes), so those historical files are not two snapshots of one model. Phase 6 CI selects exactly one of them by held-out completion cross-entropy and uses only that one checkpoint for its smoke inference. Separately, the curriculum-training workflow has now been changed so future approved runs train one continuous model: checkpoint 1 is trained from initialization, checkpoint 2 resumes from checkpoint 1 with optimizer/RNG state, and the manifest records the parent checkpoint SHA-256. The Pages deployment workflow now refuses to bundle snapshots unless that lineage is verified. Training was not launched from this Phase 6 branch; the existing data-validation/approval gate remains in place. The latest Phase 6 CI run completed with all three jobs green; frontend checks ran twice, backend pytest reported 120 passed on each of two passes, and static validator checks passed. The selected checkpoint integrity audit, single-model export, and inference smoke test also passed. However, the smoke test generated only one token and does not prove coding ability. The two actual Phase 6 acceptance tests, execution-backed project validation, Phase 5 integration, and deployment checks remain pending. The small prototype data/model and weak diagnostic results are current capability blockers; do not mark Phase 6 complete until a stronger checkpoint passes both acceptance tests. The workspace isolation fix was committed as `10591021de9050e978df816da9de93057a8f6948`; its CI run `52901418983` is in progress. No Phase 6 acceptance result is claimed at this stage.
