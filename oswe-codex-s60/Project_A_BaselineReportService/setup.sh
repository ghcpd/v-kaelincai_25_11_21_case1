#!/usr/bin/env bash
set -euo pipefail

# Resolve python interpreter
PYTHON_BIN="${PYTHON:-}"
if [ -z "$PYTHON_BIN" ]; then
  if command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="python3"
  elif command -v python >/dev/null 2>&1; then
    PYTHON_BIN="python"
  elif command -v py >/dev/null 2>&1; then
    PYTHON_BIN="py -3"
  else
    echo "Python not found. Please install Python 3 and ensure it's on PATH." >&2
    exit 1
  fi
fi

USE_VENV=true
VENV_DIR=".venv"
if [ ! -d "$VENV_DIR" ]; then
  set +e
  eval "$PYTHON_BIN -m venv \"$VENV_DIR\""
  VENV_STATUS=$?
  set -e
  if [ $VENV_STATUS -ne 0 ]; then
    echo "Warning: venv creation failed; proceeding without virtualenv" >&2
    USE_VENV=false
  fi
fi

if [ "$USE_VENV" = true ] && [ -d "$VENV_DIR" ] && [ -f "$VENV_DIR/bin/activate" ]; then
  source "$VENV_DIR/bin/activate"
  PIP_CMD="pip"
else
  PIP_CMD="$PYTHON_BIN -m pip"
fi

REQ_CONTENT=$(grep -v '^#' requirements.txt | tr -d '\n\r' || true)
if [ -n "$REQ_CONTENT" ]; then
  if ! command -v pip >/dev/null 2>&1 && ! $PYTHON_BIN -m pip --version >/dev/null 2>&1; then
    echo "pip is required to install dependencies but not found." >&2
    exit 1
  fi
  eval "$PIP_CMD install --upgrade pip"
  eval "$PIP_CMD install -r requirements.txt"
else
  echo "No external dependencies to install."
fi
