# Phase 2 — Advanced AI + Large Project Generation

## Implemented in the repository
- Prompt-to-project generation for Web, Python, Android/Kotlin, Full-stack and Desktop targets.
- Create mode for new multi-file starter projects.
- Modify mode that sends the loaded project's current files to the local model as context and asks for complete updated files.
- Strict structured response parsing and validation: safe relative paths, duplicate paths, file count, per-file limits and aggregate project size.
- Local workspace APIs to create/list projects, list/read project files, save reviewed project files and reopen projects.
- Frontend project picker, create/open/save actions, file editor, HTML preview, single-file edit and whole-project improvement workflow.
- Browser draft autosave using localStorage.
- Persistent project memory/knowledge notes stored in the local workspace and injected into generation and review prompts.
- Local AI assistance modes: explain, analyze, debug and dependency review.
- ZIP export of saved project files and project notes.
- Explicit save boundary: generation never writes to disk automatically and generated source is never executed.
- Extended timeout for model generation requests.
- CORS allowlist default includes the project's GitHub Pages origin and local development origins; users can override with `STUDIO_ALLOWED_ORIGINS`.

## Verification completed in CI
The Phase 2 workflow runs:
1. Frontend dependency install.
2. Strict TypeScript typecheck.
3. Frontend unit tests.
4. Production frontend build.
5. Python engine dependency install.
6. Backend pytest suite covering health, workspace file round-trip, traversal rejection, project create/save/load, duplicate and unsafe paths, size limits, JSON-fenced model responses, create/modify prompt context, persistent notes, AI review and ZIP export.

## Runtime requirements and honest boundaries
- The engine requires Python 3.11+ and runs on the user's device/computer.
- AI generation requires a separately installed local model server compatible with `GET /models` and `POST /chat/completions`. No weights or inference runtime are bundled.
- GitHub Actions can test the adapter and API using mocked model responses; it cannot prove actual inference on the user's Android phone.
- The hosted GitHub Pages site is only the web UI. It does not host the user's local engine or model. Android browser local-network/private-network restrictions may require a native Android shell or serving the UI locally.
- Android project scaffolding can be generated as text files, but this phase does not compile/sign APKs, run an Android emulator, install dependencies, execute generated code, or autonomously fix failures from real builds.
- Generated projects are starting points and must be reviewed and tested in their target environment.

## Completion criteria
The repository implementation and CI checks must pass. Actual local model inference and hosted-site-to-phone-localhost connectivity require the user's model runtime and physical device, so those runtime checks cannot be marked as passed without that environment.

## Manual device validation checklist
- Start the local FastAPI engine on the same Android device as the browser.
- Start a compatible local model server and confirm `/health` reports `model_ready: true`.
- Open the GitHub Pages UI on that device and check whether the browser permits the loopback request.
- Generate one small web project, save it, reload it, modify it, run the review actions, and export a ZIP.
- Repeat with a small Python project and an Android/Kotlin scaffold.
- If browser local-network restrictions block the connection, use a local-served UI or a native Android shell; do not expose the local engine publicly.
