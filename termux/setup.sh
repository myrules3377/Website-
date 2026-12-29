#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "[1/4] Installing Android terminal packages..."
pkg update -y
pkg install -y python nodejs-lts git clang rust make pkg-config libffi openssl

echo "[2/4] Installing frontend dependencies..."
npm install

echo "[3/4] Preparing the Python server environment..."
python -m venv .venv
.venv/bin/python -m pip install --upgrade pip setuptools wheel
.venv/bin/python -m pip install -r engine/requirements-android.txt

echo "[4/4] Building the local mobile website..."
npm run build:local

echo
echo "Setup complete."
echo "Start the local studio with: bash termux/start.sh"
echo "Then open http://127.0.0.1:8765 in your Android browser."
echo "The backend runs locally. AI generation needs a compatible local model server separately."
