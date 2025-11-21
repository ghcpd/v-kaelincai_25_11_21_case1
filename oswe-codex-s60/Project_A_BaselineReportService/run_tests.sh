#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Prepare environment
bash setup.sh

# Resolve python
if [ -z "${PYTHON_BIN:-}" ]; then
	if command -v python3 >/dev/null 2>&1; then
		PYTHON_BIN="python3"
	elif command -v python >/dev/null 2>&1; then
		PYTHON_BIN="python"
	elif command -v py >/dev/null 2>&1; then
		PYTHON_BIN="py -3"
	else
		echo "Python not found." >&2
		exit 1
	fi
fi

# Run tests (direct Python execution)
eval "$PYTHON_BIN tests/test_baseline_service.py"

# Collect outputs already written by tests into results/
