# Website — MY OWN AI CODE STUDIO

A mobile-first, local-first coding studio. The web interface runs in a browser while the coding engine and model remain under the user's control.

## Phase 1 foundation
- Responsive IDE workspace with file explorer, editor tabs, project controls and preview panel.
- CodeMirror editor with language modes for web, Python and Kotlin source files.
- Local FastAPI workspace service and a local-model adapter.
- No third-party AI APIs and no cloud model dependency.

## Phase 2 — Prompt-to-project foundation
- Choose a project target: Web, Python, Android/Kotlin, Full-stack or Desktop.
- Send a natural-language specification to the local model.
- Request a structured multi-file project response with setup instructions.
- Validate generated paths, duplicate names, file count and total size before showing files.
- Review generated files in the editor and explicitly save them to the local workspace.
- Existing single-file edit flow remains available.

The project generator is a local-model adapter. It does not bundle model weights, run code, or claim that generated projects have been tested. A compatible local model server must be installed and started separately.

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

Set `LOCAL_MODEL_URL` to a local OpenAI-compatible endpoint, for example a llama.cpp server at `http://127.0.0.1:8080/v1`. Set `LOCAL_MODEL_NAME` to the model name exposed by that server.

## Important mobile note
A hosted HTTPS website and a phone-local model server are separate processes. Browser security (CORS, secure-context and local-network restrictions) can prevent a hosted page from calling a phone's localhost service. For dependable local inference, serve the UI from the local service or package the UI with a local Android shell. Do not expose the local engine to the public internet.

## Security
- The local service binds to loopback by default.
- File paths are restricted to the configured workspace root.
- Generated code is returned for review and is not executed automatically.
- Generated files are not saved automatically; the user must explicitly save them.
- Never commit model weights, API keys, passwords or private tokens.

See `docs/PHASE-1.md` and `docs/PHASE-2.md` for scope and verification notes.
