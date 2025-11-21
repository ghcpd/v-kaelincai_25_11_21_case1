@echo off
echo Running tests for Project B - Enhanced Report Service

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Create results directory
if not exist results mkdir results
if not exist logs mkdir logs

REM Run tests
echo Executing test suite...
python tests\test_enhanced.py 2>&1 | tee logs\log_post.txt

echo.
echo Tests completed. Results saved to results\results_post.json
