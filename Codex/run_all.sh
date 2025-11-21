#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

./Project_A_BaselineReportService/run_tests.sh
./Project_B_EnhancedReportService/run_tests.sh

PY_BIN="${PY_BIN:-python}"
if ! command -v "$PY_BIN" >/dev/null 2>&1; then
  if command -v python3 >/dev/null 2>&1; then
    PY_BIN=python3
  else
    PY_BIN=python
  fi
fi
"$PY_BIN" aggregate_results.py
