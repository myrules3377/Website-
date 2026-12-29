# MY OWN AI CODE STUDIO

A mobile-first coding workspace with a local-first project engine. The browser UI is a frontend; the FastAPI engine and compatible local model run separately on a device or computer controlled by the user.

## Lightweight offline central engine

The FastAPI engine now includes a small deterministic language-pack generator that uses only the Python standard library. It currently ships 12 starter packs: Python, JavaScript, TypeScript, HTML, CSS, Java, Kotlin, C, C++, Dart, SQL and PHP.

- `GET /engine/languages` lists the built-in packs.
- `POST /engine/generate` accepts `language`, `project_name` and `prompt`, then returns a language-specific starter file.
- This path does not call Render, a hosted API, PyTorch or an external model server.
- It is intentionally a scaffold/template engine: it can produce valid starting structures, but it does not yet understand complex natural-language requirements or replace a trained coding model.

Example request:
```json
{"language":"python","project_name":"Study Planner","prompt":"Create a simple offline study planner"}
```

## Phase 1 foundation
- Responsive IDE workspace with project explorer, editor tabs, CodeMirror language modes and sandboxed HTML preview.
- Local FastAPI service and loopback local-model adapter.
- No third-party AI APIs or hosted model dependency.

## Phase 2 — Advanced AI + multi-file project builder
- Prompt-to-project generation for Web, Python, Android/Kotlin, Full-stack and Desktop targets.
- Local-model project modification mode with the current project's file contents as context.
- Structured JSON response parsing and validation of safe relative paths, duplicates, file count, per-file size and total project size.
- Local project create, list, open, save and reload APIs.
- Save generated/edited files only after user review and explicit save.
- Browser draft persistence so editor changes survive a page refresh on the same browser.
- Per-project memory and knowledge notes stored with the project and passed into generation and review prompts.
- Local AI assistance for explaining code, analyzing architecture/security/quality, debugging from source context and reviewing dependency configuration.
- Downloadable project ZIP export, including saved project context notes.
- Long-running model requests have an extended client timeout.
- Hosted GitHub Pages origin is included in the local engine's default CORS allowlist; additional origins can be configured explicitly.

The project generator currently uses a compatible OpenAI-style local model server. Separately, the FastAPI engine now exposes `POST /own-model/generate` for bounded CPU text generation from a locally installed, hash-verified project checkpoint. That low-level endpoint is not yet wired into the multi-file coding-agent workflow, and the tiny synthetic smoke checkpoint is not a capable coding model. Project generation quality and speed still depend on a suitable instruction-following model server.

## Run the web interface
Requires Node.js 20+:
```bash
npm install
npm run dev
```

## Run the local engine
Requires Python 3.11+:
```bash
cd engine
python -m venv .venv
# activate the virtual environment, then:
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Configure the local model server:
- `LOCAL_MODEL_URL`: OpenAI-compatible local endpoint, e.g. `http://127.0.0.1:8080/v1`.
- `LOCAL_MODEL_NAME`: model identifier served by that endpoint.
- `WORKSPACE_ROOT`: local folder where projects are stored.
- `STUDIO_ALLOWED_ORIGINS`: comma-separated browser origins permitted to call the local engine. The default includes localhost development and this repository's GitHub Pages site.

The compatible model endpoint must expose `GET /models` and `POST /chat/completions`. The owned-model route is `POST /own-model/generate` and requires PyTorch plus a valid checkpoint/manifest in `OWN_MODEL_HOME`. Keep the engine and any local model server bound to loopback; do not expose them to the public internet.

## Use the studio
1. Open the website on the same device that runs the local engine.
2. Start the local engine and a compatible local model server.
3. Check the engine status in the header.
4. Enter a project name, choose a target and describe the application.
5. Review generated files in the editor. Generated code is not executed automatically.
6. Select **Save project locally**. Use the project picker to reopen saved work.
7. Choose **Improve loaded project** to ask the model for changes with the current project files as context.

## Mobile and browser security notes
A hosted HTTPS page and a phone-local engine are separate processes. The hosted page can only use a model running on the same device if the browser allows access to the loopback service and the local engine is running. Android browser private-network permission or local-network restrictions may still block the request; a native Android wrapper or local-served UI is the reliable long-term route. GitHub Pages does not host the local engine or model weights.


## Run the complete studio locally on Android

The repository now includes a Termux setup for running both the website and the FastAPI project server on the same Android phone. This avoids the browser restriction that can affect a GitHub Pages HTTPS page calling a phone-local HTTP API.

1. Install Termux from its official F-Droid distribution or official GitHub releases.
2. In Termux, run:
   ```sh
   pkg install -y git
   git clone https://github.com/myrules3377/Website-.git
   cd Website-
   bash termux/setup.sh
   bash termux/start.sh
   ```
3. Open `http://127.0.0.1:8765` in the Android browser on that same phone.

The server binds to loopback only. Keep the Termux session open while using the studio. Full instructions and troubleshooting notes are in [docs/ANDROID-LOCAL-SERVER.md](docs/ANDROID-LOCAL-SERVER.md).

**Important:** this starts the local project/workspace backend and serves the UI. It does not install or bundle an LLM. The header reports whether a compatible local model server is available; AI generation remains unavailable until a supported model runtime is installed and connected. Model feasibility depends on the phone's RAM, storage and chipset.

## Security and limitations
- The local service binds to loopback by default.
- Workspace and project file paths are validated and constrained to the configured root.
- Generated files are returned for review; they are not saved or executed automatically.
- The engine does not claim generated projects are tested or production-ready.
- No model weights, API keys, passwords or private tokens belong in this public repository.
- A real Android emulator, Android APK build pipeline, dependency installer and autonomous test runner are not part of Phase 2.

See `docs/PHASE-1.md` and `docs/PHASE-2.md` for scope and verification details.

## Final Master Phase — Original AI Model + Complete Studio
The remaining project scope is consolidated into one final phase: [FINAL MASTER PHASE](docs/FINAL-MASTER-PHASE.md). It covers original model architecture and tokenizer, lawful training data, training/evaluation, multilingual coding, documentation-aware library support, safe project generation/testing/ZIP export, online inference service, Android offline inference, website integration, and release verification. The phase is **defined, not completed**; actual model weights, training, deployment, and acceptance tests must still be produced and verified.

## Original model starter implementation
The repository now includes a UTF-8 byte tokenizer, a compact randomly initialized decoder-only Transformer, and a reproducible starter training CLI. See [the final build prompt](docs/FINAL-PROJECT-PROMPT.md), [training guide](docs/OWN-MODEL-TRAINING.md), and [experiment guide](docs/OWN-MODEL-EXPERIMENTS.md), and [measured experiment report](docs/OWN-MODEL-EXPERIMENT-REPORT.md). A GitHub Actions CPU smoke experiment trains a tiny randomly initialized model on synthetic multilingual/code strings, reloads its checkpoint, runs inference, and uploads the result as an artifact. This proves the training/inference pipeline only; it is not a useful coding model. A real model still needs a sizeable, legally permitted dataset and measured training/evaluation.
