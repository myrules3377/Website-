# MY OWN VIP — Offline Code Studio

A mobile-first, browser-based coding workspace designed to work offline after its first successful load.

## Offline-first behavior

- The Studio has no external or local generation server, HTTP API, or model installer.
- Project drafts, workspace tabs, and saved projects are stored in this browser using localStorage.
- Website preview runs inside a sandboxed browser frame.
- Project ZIP files are created in the browser and downloaded directly to the device.
- The service worker caches the Studio shell and same-origin assets so it can reopen offline after the first successful visit and cache installation.

## Built-in offline project templates

The browser generator currently includes complete starter projects for:
- Premium Notes Manager
- Calculator
- To-Do / Task Manager

These are deterministic local templates, not a general-purpose trained AI model. Unsupported requests are reported honestly; the Studio will not substitute a generic landing page.

## Own-model inference development

The repository now includes a Python reference inference runner for the original project-owned checkpoints. It verifies the checkpoint bundle and runs bounded local generation without third-party pretrained weights or cloud inference APIs.

From the `engine` directory, after installing `requirements-training.txt`:

```bash
PYTHONPATH=. python -m own_model.inference_cli \
  --model-dir /path/to/your/checkpoint-bundle \
  --prompt "Write a Python function that adds two numbers." \
  --max-new-tokens 8
```

This runner is for engineering validation, not a website feature. It does not make PyTorch run in GitHub Pages, and it does not establish coding quality. The current model's earlier coding diagnostic was 0/5 on both training passes.

## Use the Studio

1. Open the GitHub Pages website while connected to the internet for the initial load.
2. Keep it open briefly so the service worker can install and cache the app files.
3. After that, reopen the Studio from the same browser; it should work offline when the cached app shell is available.
4. Choose a supported offline template and select **Build offline project**.
5. Edit files in the workspace. Drafts save automatically to this browser.
6. Use **Save project** to keep a named local copy, or **ZIP** to export the complete source project.

## Important limitations

- GitHub Pages is the initial static host, so the first visit and future published updates require internet access.
- Offline access is available only after the website's files have been cached by the browser. Clearing browser site data may remove the cache and locally saved projects.
- The built-in browser generator supports a limited set of deterministic web templates. General-purpose AI code generation, AI debugging, Android/Flutter/native builds, and arbitrary AI project modification are not included. No server is part of this build.
- The Python inference runner is not integrated into the website. No browser-side model runtime or phone performance claim is made.
- Browser localStorage has limited capacity. Export important work as ZIP backups.

## Development

Requires Node.js 20+ on a development machine:

```bash
npm install
npm run typecheck
npm test
npm run build
```

The deployed browser application does not require Node.js, Python, a local server, or an API backend to run its supported offline features.


## Built-in model

The project's own model package is bundled into the website build and loads automatically when the Studio starts. There is no user-facing model ZIP upload or import workflow. The ZIP export button is only for downloading your source-code project; it is not a model installer. The model runtime supports only the verified V3 architecture and runs locally in the browser. Model loading and integrity checks do not certify coding quality; review generated output carefully.
