#!/bin/bash

echo "Running tests for Project B - Enhanced Report Service"

# Activate virtual environment
if [ -f "venv/Scripts/activate" ]; then
    source venv/Scripts/activate
elif [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

# Create results directory
mkdir -p results
mkdir -p logs

# Run tests
echo "Executing test suite..."
python tests/test_enhanced.py 2>&1 | tee logs/log_post.txt

echo ""
echo "Tests completed. Results saved to results/results_post.json"
