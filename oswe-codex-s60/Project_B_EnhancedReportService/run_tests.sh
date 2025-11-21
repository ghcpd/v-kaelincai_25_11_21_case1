#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

bash setup.sh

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

eval "$PYTHON_BIN tests/test_enhanced_service.py"
