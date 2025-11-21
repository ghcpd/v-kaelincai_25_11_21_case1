#!/usr/bin/env bash
set -e
ROOT_DIR=$(pwd)

# Project A

# Project B

# Aggregate results
python tools/run_all_python.py

echo "All tests complete. Aggregated results in results/ and compare_report.md"
