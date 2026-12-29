#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -x "$ROOT/.venv/bin/python" ]; then
  echo "Python environment missing. Run: bash termux/setup.sh"
  exit 1
fi

if [ ! -f "$ROOT/dist/index.html" ]; then
  echo "Website build missing. Building the local version now..."
  npm run build:local
fi

cd "$ROOT/engine"
echo "MY OWN AI CODE STUDIO is starting on http://127.0.0.1:8765"
echo "Keep this Termux session open while using the studio."
exec "$ROOT/.venv/bin/python" -m uvicorn app.main:app --host 127.0.0.1 --port 8765
