#!/usr/bin/env bash
# 开发模式启动（Linux/macOS）
set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -d .venv ]; then
  echo "[run_dev] Creating venv..."
  python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

if ! python -c "import fastapi" 2>/dev/null; then
  echo "[run_dev] Installing requirements..."
  pip install -q -r requirements.txt
fi

export CDES_DEBUG=true
export CDES_HOST=${CDES_HOST:-127.0.0.1}
export CDES_PORT=${CDES_PORT:-5000}

echo "[run_dev] Starting uvicorn on http://${CDES_HOST}:${CDES_PORT}"
exec python -m uvicorn cdes.main:app --host "${CDES_HOST}" --port "${CDES_PORT}" --reload
