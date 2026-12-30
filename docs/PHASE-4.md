# Phase 4 — Own-model project workflow and final Studio integration

## Goal
Connect the Studio's already-verified, project-owned browser runtime to the real project workspace. Preserve offline-only inference, make model readiness truthful, and keep generated output separate until the user reviews it.

## Implemented
- The existing Run task on my model action now sends the user's task, project name, create/modify mode, active file path, and a bounded excerpt of the active file to the imported project-owned model.
- The prompt places the user's task at the end because the current V3 checkpoint has a short 128-token context window; runtime truncation therefore prioritizes the user's instruction.
- Raw output is saved into a separate model-output.md review draft. The selected source file is not overwritten automatically.
- The UI explicitly reports that SHA-256/runtime verification means the model is loadable for local inference, not that its coding quality is certified.
- Added safe relative-path checks for new files and ZIP export. ZIP export rejects absolute paths, traversal segments, backslashes, duplicate paths, more than 200 files, files above 2 MB, and projects above 10 MB.
- Existing device-local workspace persistence, project save/open, manual editing, preview, and ZIP export remain available.
- No hosted AI API, third-party pretrained model, cloud inference, or local HTTP server was introduced.
- Added unit tests for project-aware prompt construction, task bounds, path safety, duplicate/size/file-count checks, and review-draft behavior.

## Verification
GitHub Actions runs:
- Frontend verification pass 1: TypeScript typecheck, Vitest suite, production build.
- Frontend verification pass 2: TypeScript typecheck, Vitest suite, production build.
- Backend verification pass 1: complete pytest -q tests suite.
- Backend verification pass 2: complete pytest -q tests suite.
- Both original Run #59 checkpoints are audited, exported, and exercised by real inference smoke tests in CI.

## Honest limits
- The browser adapter still supports only the explicitly implemented V3 RoPE/GQA/RMSNorm/SwiGLU architecture and Float32 CPU inference.
- The checkpoint is only 141,056 unique parameters and was randomly initialized. Prior coding diagnostic was 0/5. This phase connects it to project context; it does not make it a capable or reliable coding model.
- The model's context length is only 128 tokens and generation remains capped at 64 tokens. Project context is therefore deliberately very small.
- Generated model output is a draft only. The Studio does not automatically apply it, run generated code, or claim tests passed.
- Android native inference and performance on a physical phone are not verified by GitHub-hosted CI. The browser app can be opened on Android, but device-specific speed/memory claims are not made.
- GitHub Pages deployment is not performed by this feature branch until changes are merged into the deployment branch.

## Acceptance checklist
- [x] Own-model task is connected to the current project workspace.
- [x] Active-file context is included within a bounded prompt.
- [x] Model output is stored separately for user review.
- [x] Source files are not silently overwritten.
- [x] Runtime readiness copy distinguishes package verification from model quality.
- [x] File and ZIP path/size limits are enforced.
- [x] Tests cover workflow and ZIP safety behavior.
- [x] CI runs two complete frontend verification passes and two complete backend pytest passes.
- [ ] Physical Android device runtime/performance check — not available in hosted CI; not claimed.

**Phase 4 implementation status:** Complete for the tested browser Studio workflow and CI scope. Physical Android performance and useful coding-model quality remain unverified/not achieved.
