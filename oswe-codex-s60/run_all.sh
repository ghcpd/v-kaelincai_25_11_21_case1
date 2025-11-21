#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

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

# Run baseline tests
bash Project_A_BaselineReportService/run_tests.sh

# Run enhanced tests
bash Project_B_EnhancedReportService/run_tests.sh

# Aggregate results
eval "$PYTHON_BIN aggregate_results.py"

# Copy results/logs to root results directory
mkdir -p results
cp Project_A_BaselineReportService/results/results_pre.json results/ || true
cp Project_B_EnhancedReportService/results/results_post.json results/ || true
cp Project_A_BaselineReportService/logs/log_pre.txt results/ || true
cp Project_B_EnhancedReportService/logs/log_post.txt results/ || true

echo "Run complete. See compare_report.md and results/*." 
