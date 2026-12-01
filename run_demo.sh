#!/usr/bin/env bash
# Khởi tạo môi trường, kiểm tra artifact rồi mở API và giao diện cùng một cổng.
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi
if [[ -x .venv/bin/python ]]; then
  PYTHON=.venv/bin/python
else
  PYTHON=.venv/Scripts/python.exe
fi
"$PYTHON" -m pip install -r requirements-runtime.txt
"$PYTHON" -m src.prepare_demo
exec "$PYTHON" -m uvicorn src.api:app --host "${LISTEN_ADDRESS:-127.0.0.1}" --port "${PORT:-8000}"
