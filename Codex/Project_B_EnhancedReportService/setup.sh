#!/usr/bin/env bash
set -euo pipefail

PY_BIN="${PY_BIN:-python}"
if ! command -v "$PY_BIN" >/dev/null 2>&1; then
  if command -v python3 >/dev/null 2>&1; then
    PY_BIN=python3
  else
    PY_BIN=python
  fi
fi

if [ ! -d ".venv" ]; then
  "$PY_BIN" -m venv .venv
fi

if [[ "${OS:-}" == "Windows_NT" ]]; then
  source .venv/Scripts/activate
else
  source .venv/bin/activate
fi

"$PY_BIN" -m pip install --upgrade pip >/dev/null
"$PY_BIN" -m pip install -r requirements.txt >/dev/null
