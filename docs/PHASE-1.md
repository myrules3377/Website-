# Phase 1 — Mobile Foundation + Local Mini AI

## Included in this repository foundation
- Responsive IDE shell with activity rail, project/file explorer, editor tabs and mobile layout.
- CodeMirror editor with HTML, JavaScript, CSS, Python and JSON language support.
- HTML preview panel using a sandboxed iframe.
- Local FastAPI service for workspace file read/write and health checks.
- Local model adapter for an OpenAI-compatible llama.cpp-style endpoint on loopback.
- No external AI model APIs; no automatic execution of generated source.
- GitHub Actions CI for frontend type-check/build/test and backend tests.

## Runtime boundaries
The web app is the IDE interface; the local engine and model are separate processes. A hosted HTTPS frontend may not be allowed by the browser to access a phone's localhost service. Local-first usage should serve the interface from the local service or a local Android wrapper. A native Android emulator is not part of this browser-only foundation.

## Phase 1 verification checklist
1. Frontend dependency install, strict TypeScript check, production build and unit test.
2. Backend dependency install, health route, workspace read/write and path traversal tests.
3. Repeat both verification passes after any fixes.
4. Verify actual phone-browser layout and local model inference on the target Android device before calling the phase fully complete.
