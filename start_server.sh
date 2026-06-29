#!/usr/bin/env bash
set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$BACKEND_DIR/.venv"

cd "$BACKEND_DIR"

if [ ! -d "$VENV_DIR" ]; then
  python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

python - <<'PY' >/dev/null 2>&1 || pip install ".[dev]"
import fastapi
import uvicorn
PY

exec uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

