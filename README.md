# Website — MY OWN AI CODE STUDIO

A mobile-first, local-first coding studio foundation. The web interface is designed to work from a phone browser while the coding engine and model remain under the user's control.

## Phase 1 foundation
- Responsive IDE workspace with file explorer, editor tabs, project controls and preview panel.
- CodeMirror editor with language modes for web, Python and Kotlin source files.
- Local FastAPI workspace service for project/file operations.
- Local model adapter targeting a llama.cpp-compatible server on the same device/network.
- No third-party AI APIs and no cloud model dependency.
- CI checks for frontend build, type-check and backend tests.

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

Set `LOCAL_MODEL_URL` to a local OpenAI-compatible endpoint, for example a llama.cpp server at `http://127.0.0.1:8080/v1`. This is a local protocol adapter, not a hosted AI API. The model must be installed and started separately.

## Important mobile note
A hosted HTTPS website and a phone-local model server are separate processes. Browser security (CORS, secure-context and local-network restrictions) can prevent a hosted page from calling localhost. For dependable local inference, serve the UI from the phone-local service or package the UI with a local Android shell. Do not expose the local engine to the public internet.

## Security
- The local service binds to loopback by default.
- File paths are restricted to the configured workspace root.
- Generated code is saved as text; it is not executed automatically.
- Never commit model weights, API keys, passwords or private tokens.

See `docs/PHASE-1.md` for scope and verification notes.
