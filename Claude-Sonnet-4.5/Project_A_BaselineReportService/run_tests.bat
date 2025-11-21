@echo off
echo Running tests for Project A - Baseline Report Service

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Create results directory
if not exist results mkdir results
if not exist logs mkdir logs

REM Run tests
echo Executing test suite...
python tests\test_baseline.py 2>&1 | tee logs\log_pre.txt

echo.
echo Tests completed. Results saved to results\results_pre.json
