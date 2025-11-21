#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  ./setup.sh
fi
if [[ "${OS:-}" == "Windows_NT" ]]; then
  source .venv/Scripts/activate
else
  source .venv/bin/activate
fi
python tests/test_runner.py
