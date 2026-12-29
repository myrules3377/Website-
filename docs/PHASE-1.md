# Phase 1 — Mobile Foundation + Local Mini AI

## Foundation delivered
- Responsive IDE shell with activity rail, project/file explorer, editor tabs and mobile layout.
- CodeMirror editor with HTML, JavaScript, CSS, Python and JSON language support.
- HTML preview panel using a sandboxed iframe.
- Local FastAPI service for workspace file read/write and health checks.
- Local model adapter for an OpenAI-compatible llama.cpp-style endpoint on loopback.
- No external AI model APIs; no automatic execution of generated source.
- GitHub Actions CI for frontend type-check/build/test and backend tests.

## Runtime boundaries
The web app is the IDE interface; the local engine and model are separate processes. A hosted HTTPS frontend may not be allowed by the browser to access a phone's localhost service. Local-first usage should serve the interface from the local service or a local Android wrapper. A native Android emulator is not part of this browser-only foundation.

## Verification
The Phase 1 CI workflow passed on the main branch (frontend install, TypeScript check, unit test, production build, backend dependency install and pytest). Visual testing on the target Android phone and actual local model inference remain device/runtime checks, not something GitHub CI can prove.
