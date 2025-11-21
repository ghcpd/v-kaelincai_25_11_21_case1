#!/bin/bash

echo "==============================================================="
echo "Running All Tests - Baseline and Enhanced Report Services"
echo "==============================================================="

# Create main results directory
mkdir -p results

echo ""
echo "==============================================================="
echo "Phase 1: Running Project A (Baseline) Tests"
echo "==============================================================="

cd Project_A_BaselineReportService

# Check if setup was run
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Running setup..."
    if [ -f "setup.sh" ]; then
        chmod +x setup.sh
        ./setup.sh
    else
        bash setup.sh
    fi
fi

# Run tests
if [ -f "run_tests.sh" ]; then
    chmod +x run_tests.sh
    ./run_tests.sh
else
    bash run_tests.sh
fi

cd ..

echo ""
echo "==============================================================="
echo "Phase 2: Running Project B (Enhanced) Tests"
echo "==============================================================="

cd Project_B_EnhancedReportService

# Check if setup was run
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Running setup..."
    if [ -f "setup.sh" ]; then
        chmod +x setup.sh
        ./setup.sh
    else
        bash setup.sh
    fi
fi

# Run tests
if [ -f "run_tests.sh" ]; then
    chmod +x run_tests.sh
    ./run_tests.sh
else
    bash run_tests.sh
fi

cd ..

echo ""
echo "==============================================================="
echo "Phase 3: Aggregating Results"
echo "==============================================================="

# Copy results to main results directory
cp Project_A_BaselineReportService/results/results_pre.json results/ 2>/dev/null || echo "Baseline results not found"
cp Project_B_EnhancedReportService/results/results_post.json results/ 2>/dev/null || echo "Enhanced results not found"
cp Project_A_BaselineReportService/logs/log_pre.txt results/ 2>/dev/null || echo "Baseline logs not found"
cp Project_B_EnhancedReportService/logs/log_post.txt results/ 2>/dev/null || echo "Enhanced logs not found"

echo ""
echo "==============================================================="
echo "Phase 4: Generating Comparison Report"
echo "==============================================================="

python generate_comparison_report.py

echo ""
echo "==============================================================="
echo "All Tests Completed!"
echo "==============================================================="
echo ""
echo "Results Location:"
echo "  - Baseline results: results/results_pre.json"
echo "  - Enhanced results: results/results_post.json"
echo "  - Comparison report: results/compare_report.md"
echo ""
echo "To view the comparison report:"
echo "  cat results/compare_report.md"
echo ""
