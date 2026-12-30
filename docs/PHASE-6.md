# Phase 6 — Multi-file project generation and long-code validation

## Status

**IN PROGRESS — not accepted and not complete.** Safe static project validation and CI smoke coverage have now been added; actual-checkpoint acceptance remains pending. This document records the initial repository audit and defines the two Phase 6 acceptance tests. A green unit-test suite alone is not sufficient: both tests must run against the actual owned-model checkpoint and produce inspectable artifacts.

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
- Keep generation isolated per workspace and reject stale/cross-workspace results.
- Enforce existing project export limits and reject duplicate or unsafe paths.
- Add robust project-level diagnostics and execution-backed tests where a safe local runner exists. Never execute untrusted generated code in the main browser page or claim that a lightweight parser is a security sandbox.
- Track substantive line counts from actual generated file contents and record hashes for the final artifact.
- Use held-out task specifications that are not included in training data. Keep training, validation, and acceptance-test data separated.
- Do not promote or bundle a checkpoint unless both Phase 6 tests pass on the actual checkpoint and all existing Phase 5 gates remain green.

## Known technical risks / blockers

- The current checkpoint's small random-initialized architecture and earlier weak coding results are not evidence of the ability to pass either Phase 6 test.
- The checkpoint context window and 256-token maximum request cap create a substantial orchestration burden for large projects. The continuation protocol must be measured; it must not pretend the model can reliably maintain thousands of lines of global context.
- GitHub-hosted CI can validate the browser and CPU workflow, but cannot prove performance on the user's Android device.
- GitHub Pages is static hosting. All inference must remain in the supported browser runtime.

## Acceptance evidence required

- Machine-readable reports for each independent checkpoint and each of the two Phase 6 tests.
- Multi-file report: generated file manifest, hashes, cross-file checks, defect/repair trace, test command outputs, and final pass/fail.
- Long-code report: per-file substantive line counts, total count greater than 5,000, duplicate/filler analysis, syntax/dependency checks, test outputs, and final pass/fail.
- Full frontend typecheck, unit tests, production build, and backend pytest suite.
- A second-pass review of every changed file and workflow; no skipped or softened gates.
- Final branch integration and deployment verification before Phase 6 is called complete.

## Initial audit conclusion

Phase 6 is authorized and its work branch has been created from the Phase 5 verification head. The first structured chunk-generation path, explicit file replacement, bounded format retries, structural-diagnostic repair loop, and unit tests have been added to the branch. Real-checkpoint capability evidence, project-level validation, CI success on the latest commit, and integration/deployment checks are still pending. No Phase 6 acceptance result is claimed at this stage.
