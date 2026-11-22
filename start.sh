#!/usr/bin/env bash
# Start backend (FastAPI on :8000) and frontend (Vite on :5173) together.
# First run installs dependencies automatically. Ctrl+C stops both.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"

[ -f "$ROOT/.env" ] || { cp "$ROOT/.env.example" "$ROOT/.env"; echo "Created .env from .env.example (add YOUTUBE_API_KEY to enable videos)."; }

# --- Backend ---
cd "$ROOT/backend"
if [ ! -d .venv ]; then
  echo "Setting up Python virtualenv..."
  python3 -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
fi
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=.venv/Scripts/python; fi  # Linux/macOS vs Git Bash on Windows

# --- Frontend ---
cd "$ROOT/frontend"
[ -d node_modules ] || { echo "Installing frontend packages..."; npm install --silent; }

cleanup() { echo; echo "Stopping..."; kill 0 2>/dev/null || true; }
trap cleanup INT TERM EXIT

(cd "$ROOT/backend" && "$PY" -m uvicorn app.main:app --reload --port 8000) &
(cd "$ROOT/frontend" && npm run dev -- --host 127.0.0.1) &

echo ""
echo "  Backend : http://127.0.0.1:8000  (API docs: http://127.0.0.1:8000/docs)"
echo "  Frontend: http://127.0.0.1:5173"
echo ""
wait
