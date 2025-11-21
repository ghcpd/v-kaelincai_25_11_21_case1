#!/usr/bin/env bash
set -e
ROOT=$(pwd)

# Run baseline tests
echo "Running baseline tests..."
bash Project_A_BaselineReportService/run_tests.sh || true

# Run enhanced tests
echo "Running enhanced tests..."
bash Project_B_EnhancedReportService/run_tests.sh || true

# Compare
python compare_results.py

echo "All done. See ./results/compare_report.md"
