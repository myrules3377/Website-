# Phase 3 — Personal Studio Experience (In Progress)

## Implemented in this branch
- Added a Customer Requirements Form to the AI workbench.
- Added question-limit choices: 0, 5, 6, 7, 8, 9, 10, 15, and Custom.
- Custom limit accepts 0–10,000; invalid limits are rejected by the UI and API.
- Added a requirements-question endpoint that asks the configured model for project-specific questions.
- Enforced the requested maximum on the backend, even if a model returns too many questions.
- A zero limit returns immediately without calling the model.
- Answers can be applied to the project prompt before code generation.

## Existing Phase 1 and Phase 2 audit
- The IDE foundation, editor, project workspace, preview, and local engine APIs are present.
- Multi-file project generation, project modification, project memory, assistance modes, and ZIP export are present.
- Existing GitHub Actions runs for the prior foundation report successful checks.
- The original model is NOT present yet: there are no owned model weights, tokenizer, architecture, or training engine in the repository.
- The current backend still expects a separately running OpenAI-compatible local model endpoint. This is a temporary adapter, not the user's own model and not evidence of model training.

## Verification boundary
- This branch must pass frontend typecheck, frontend tests/build, and backend pytest in GitHub Actions.
- Mocked tests validate the requirements-question endpoint and its limit enforcement.
- Actual question generation requires a working model runtime; it cannot be verified while no model is installed.
- Phase 3 remains in progress until the redesigned personal workflow, mobile layout, and runtime states are fully checked.
