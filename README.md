# MY OWN VIP — Offline Code Studio

A mobile-first, browser-based coding workspace designed to work offline after its first successful load.

## Offline-first behavior

- No AI backend URL, local HTTP API, online model connection, or terminal service is required by the website.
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
- The built-in generator supports only the listed templates. General-purpose AI code generation, AI debugging, and arbitrary project modification are not included in this offline-only build.
- Browser localStorage has limited capacity. Export important work as ZIP backups.

## Development

Requires Node.js 20+ on a development machine:

```bash
npm install
npm run typecheck
npm test
npm run build
```

The deployed browser application does not require Node.js, Python, Termux, a local server, or an API backend to run its supported offline features.
