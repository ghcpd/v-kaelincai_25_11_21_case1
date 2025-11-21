# Quick Start Guide

Get started with the Operational Report Enhancement evaluation in 5 minutes!

## Prerequisites Check

✓ Python 3.8 or higher installed
✓ pip available
✓ Command line access

### Verify Python Installation

```bash
python --version
```

Should show Python 3.8 or higher.

## Step 1: Navigate to Project Directory

```bash
cd e:\acv_data\bug_bash\2025_11_21\case_1\sonnet
```

## Step 2: Run All Tests (Single Command)

### Windows

```bash
run_all.bat
```

### Linux/Mac

```bash
chmod +x run_all.sh
./run_all.sh
```

That's it! The script will:
1. ✓ Set up Project A (Baseline) environment
2. ✓ Run Project A tests
3. ✓ Set up Project B (Enhanced) environment
4. ✓ Run Project B tests
5. ✓ Generate comparison report

## Step 3: View Results

### Quick Summary

The script outputs a summary at the end showing:
- Total tests run
- Pass/fail counts
- Performance improvements
- Enhancement metrics

### Detailed Comparison Report

**Windows:**
```bash
type results\compare_report.md
```

**Linux/Mac:**
```bash
cat results/compare_report.md
```

### JSON Results

**Baseline results:**
```bash
type results\results_pre.json     # Windows
cat results/results_pre.json      # Linux/Mac
```

**Enhanced results:**
```bash
type results\results_post.json    # Windows
cat results/results_post.json     # Linux/Mac
```

## Expected Output

### Console Output Example

```
===============================================================
Running All Tests - Baseline and Enhanced Report Services
===============================================================

===============================================================
Phase 1: Running Project A (Baseline) Tests
===============================================================
Setting up Project A - Baseline Report Service
...

============================================================
BASELINE REPORT SERVICE - TEST EXECUTION
============================================================

Running: Normal Flow - Daily KPI Core Request
✓ PASSED in 0.0523s

Running: Malformed Input - Missing Date Range
✓ PASSED in 0.0012s

...

TEST SUMMARY
============================================================
Total Tests: 15
Passed: 13
Failed: 2
Pass Rate: 86.7%
Average Execution Time: 0.0342s

===============================================================
Phase 2: Running Project B (Enhanced) Tests
===============================================================
...

TEST SUMMARY
============================================================
Total Tests: 15
Passed: 15
Failed: 0
Pass Rate: 100.0%
Average Execution Time: 0.0089s

Enhancement Metrics:
  Cache Hit Capable: 3
  Pre-aggregation Used: 10
  Layered Loading: 1
  Freshness Tracking: 2

===============================================================
All Tests Completed!
===============================================================
```

## What You'll See

### Performance Improvements

- **Latency Reduction**: ~90-98% faster queries
- **Cache Hits**: Ultra-fast repeated queries
- **Layered Loading**: Progressive data fetching
- **Circuit Breaking**: Overload protection

### Test Coverage

- 15 scenarios covering:
  - ✓ Standard flows
  - ✓ Peak load handling
  - ✓ Error handling
  - ✓ Export optimization
  - ✓ Data freshness

### Enhancement Features

- ✓ In-memory caching with LRU
- ✓ Pre-aggregated OLAP queries
- ✓ Layered data loading
- ✓ Freshness tracking
- ✓ Circuit breaker
- ✓ Async export queue

## Troubleshooting

### "Python not found"

Install Python 3.8+ from python.org

### "pip not found"

```bash
python -m ensurepip --upgrade
```

### "Permission denied" (Linux/Mac)

```bash
chmod +x run_all.sh
chmod +x Project_A_BaselineReportService/setup.sh
chmod +x Project_A_BaselineReportService/run_tests.sh
chmod +x Project_B_EnhancedReportService/setup.sh
chmod +x Project_B_EnhancedReportService/run_tests.sh
```

### Tests Fail to Run

Manually set up environment:

**Project A:**
```bash
cd Project_A_BaselineReportService
python -m venv venv
venv\Scripts\activate.bat          # Windows
# or
source venv/bin/activate           # Linux/Mac
pip install -r requirements.txt
python tests\test_baseline.py      # Windows
python tests/test_baseline.py      # Linux/Mac
cd ..
```

**Project B:**
```bash
cd Project_B_EnhancedReportService
python -m venv venv
venv\Scripts\activate.bat          # Windows
# or
source venv/bin/activate           # Linux/Mac
pip install -r requirements.txt
python tests\test_enhanced.py      # Windows
python tests/test_enhanced.py      # Linux/Mac
cd ..
```

### Results Not Generated

Check that both projects completed successfully:

```bash
dir Project_A_BaselineReportService\results    # Windows
dir Project_B_EnhancedReportService\results    # Windows

ls Project_A_BaselineReportService/results     # Linux/Mac
ls Project_B_EnhancedReportService/results     # Linux/Mac
```

## Next Steps

### Explore the Code

**Baseline implementation:**
```
Project_A_BaselineReportService/src/baseline_service.py
```

**Enhanced implementation:**
```
Project_B_EnhancedReportService/src/enhanced_service.py
```

### Review Test Scenarios

```
test_scenarios.json
```

Or see detailed documentation:
```
TEST_SCENARIOS_DOCUMENTATION.md
```

### Modify and Re-run

1. Edit service implementation
2. Edit test scenarios (optional)
3. Re-run: `run_all.bat` or `./run_all.sh`
4. Compare new results

## Manual Project Execution

If you want to run projects individually:

### Run Only Baseline

```bash
cd Project_A_BaselineReportService
setup.bat && run_tests.bat                    # Windows
./setup.sh && ./run_tests.sh                  # Linux/Mac
```

### Run Only Enhanced

```bash
cd Project_B_EnhancedReportService
setup.bat && run_tests.bat                    # Windows
./setup.sh && ./run_tests.sh                  # Linux/Mac
```

### Generate Comparison

```bash
python generate_comparison_report.py
```

## Understanding the Results

### Key Metrics to Look For

1. **Pass Rate Delta**: Enhanced should have ≥ baseline
2. **Latency Reduction**: Should show 80-95% improvement
3. **Enhancement Features**: All 4 features should be utilized
4. **Edge Cases**: All error handling tests should pass

### What Success Looks Like

✓ **Enhanced pass rate** = 100%
✓ **Baseline pass rate** = 80-90% (expected, lacks features)
✓ **Latency reduction** > 80%
✓ **All enhancement features** present

### Red Flags

⚠ Enhanced pass rate < baseline
⚠ Latency reduction < 50%
⚠ Enhancement features not detected
⚠ Error handling failures

## Time Requirements

- **Initial setup**: ~2-3 minutes (downloads dependencies)
- **Test execution**: ~10-30 seconds
- **Report generation**: ~1 second
- **Total first run**: ~3-5 minutes
- **Subsequent runs**: ~30 seconds

## File Sizes

- Total project: ~5 MB (with venv)
- Results: ~100 KB
- Logs: ~50 KB

## Need Help?

1. Check **README.md** for comprehensive documentation
2. See **TEST_SCENARIOS_DOCUMENTATION.md** for test details
3. Review individual project READMEs:
   - `Project_A_BaselineReportService/README.md`
   - `Project_B_EnhancedReportService/README.md`

## Success Checklist

After running, verify:

- [ ] Both projects set up successfully
- [ ] Baseline tests completed (13-15 passed)
- [ ] Enhanced tests completed (15 passed)
- [ ] Results files generated in `results/`
- [ ] Comparison report created
- [ ] Report shows performance improvement

## Quick Reference Commands

### Full Run
```bash
run_all.bat              # Windows
./run_all.sh             # Linux/Mac
```

### View Report
```bash
type results\compare_report.md     # Windows
cat results/compare_report.md      # Linux/Mac
```

### Clean Up
```bash
rmdir /s /q Project_A_BaselineReportService\venv           # Windows
rmdir /s /q Project_B_EnhancedReportService\venv           # Windows
del /q results\*.*                                          # Windows

rm -rf Project_A_BaselineReportService/venv                # Linux/Mac
rm -rf Project_B_EnhancedReportService/venv                # Linux/Mac
rm -f results/*                                             # Linux/Mac
```

---

**Ready to start? Run: `run_all.bat` (Windows) or `./run_all.sh` (Linux/Mac)**
