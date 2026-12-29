# Run MY OWN AI CODE STUDIO on Android (Termux)

This setup runs the FastAPI project server and serves the built website from the **same Android phone**. The service binds to `127.0.0.1` only; it is not exposed to the public internet.

## 1. Install Termux

Install Termux from its official F-Droid distribution or the official Termux GitHub releases. Do not use an unofficial repackaged APK. Open Termux and allow storage access only if you need to import/export files outside the repository.

## 2. Download this repository

In Termux:

```sh
pkg update -y
pkg install -y git
git clone https://github.com/myrules3377/Website-.git
cd Website-
```

## 3. Install and build

```sh
bash termux/setup.sh
```

The setup installs Node.js and Python build dependencies, creates a private virtual environment, installs the Android-compatible backend requirements, and builds the website locally.

## 4. Start the server

```sh
bash termux/start.sh
```

Keep Termux running. Open this address in the Android browser on the same phone:

```
http://127.0.0.1:8765
```

The website and API are now served from the same local origin. This avoids relying on a GitHub Pages HTTPS page to call a phone-local HTTP API.

## 5. Check server status

Open:

```
http://127.0.0.1:8765/health
```

A healthy backend returns `"status": "ok"`. `"model_ready": false` means the project server is running but no compatible local model server is connected.

## Local model requirement

The FastAPI server is the project/workspace backend; it is not itself an LLM. AI generation requires a separate model runtime that exposes OpenAI-compatible `GET /v1/models` and `POST /v1/chat/completions`. The default endpoint is `http://127.0.0.1:8080/v1`; configure `LOCAL_MODEL_URL` and `LOCAL_MODEL_NAME` before starting the engine if needed.

Model weights are not included in this repository. Phone RAM, free storage, chipset support and model size determine whether local inference is practical. Do not assume that a model will run smoothly on every Android phone.

## Important Android notes

- Keep the Termux session open while using the studio. Android may stop background processes to save battery.
- For longer sessions, keep the phone charged and disable battery optimization for Termux only if Android is repeatedly stopping it.
- The server listens on loopback only. Do not change the host to `0.0.0.0` or expose this development service to the internet.
- Projects are stored under the engine workspace directory inside the repository by default. Back them up before uninstalling Termux or deleting the repository.
- This is a local web app/server workflow, not a native APK. A real on-device model runtime and native Android app packaging are separate tasks.
