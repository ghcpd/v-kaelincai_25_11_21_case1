@echo off
echo ===============================================================
echo Running All Tests - Baseline and Enhanced Report Services
echo ===============================================================

REM Create main results directory
if not exist results mkdir results

echo.
echo ===============================================================
echo Phase 1: Running Project A (Baseline) Tests
echo ===============================================================

cd Project_A_BaselineReportService

REM Check if setup was run
if not exist venv (
    echo Virtual environment not found. Running setup...
    call setup.bat
)

REM Run tests
call run_tests.bat

cd ..

echo.
echo ===============================================================
echo Phase 2: Running Project B (Enhanced) Tests
echo ===============================================================

cd Project_B_EnhancedReportService

REM Check if setup was run
if not exist venv (
    echo Virtual environment not found. Running setup...
    call setup.bat
)

REM Run tests
call run_tests.bat

cd ..

echo.
echo ===============================================================
echo Phase 3: Aggregating Results
echo ===============================================================

REM Copy results to main results directory
copy Project_A_BaselineReportService\results\results_pre.json results\ >nul 2>&1
copy Project_B_EnhancedReportService\results\results_post.json results\ >nul 2>&1
copy Project_A_BaselineReportService\logs\log_pre.txt results\ >nul 2>&1
copy Project_B_EnhancedReportService\logs\log_post.txt results\ >nul 2>&1

echo.
echo ===============================================================
echo Phase 4: Generating Comparison Report
echo ===============================================================

python generate_comparison_report.py

echo.
echo ===============================================================
echo All Tests Completed!
echo ===============================================================
echo.
echo Results Location:
echo   - Baseline results: results\results_pre.json
echo   - Enhanced results: results\results_post.json
echo   - Comparison report: results\compare_report.md
echo.
echo To view the comparison report:
echo   type results\compare_report.md
echo.
