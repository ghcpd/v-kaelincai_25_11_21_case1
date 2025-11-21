# Results Directory

This directory contains aggregated test results from both projects.

## Files Generated During Test Execution

- `results_pre.json` - Baseline (Project A) test results
- `results_post.json` - Enhanced (Project B) test results  
- `log_pre.txt` - Baseline execution logs
- `log_post.txt` - Enhanced execution logs
- `compare_report.md` - Comprehensive comparison report

## How to View Results

### JSON Results

View detailed test results:

**Windows:**
```bash
type results_pre.json
type results_post.json
```

**Linux/Mac:**
```bash
cat results_pre.json
cat results_post.json
```

### Comparison Report

View the markdown comparison report:

**Windows:**
```bash
type compare_report.md
```

**Linux/Mac:**
```bash
cat compare_report.md
```

Or open in any markdown viewer for better formatting.

## Result Structure

Each result JSON contains:

```json
{
  "project": "Project name",
  "timestamp": "Execution timestamp",
  "summary": {
    "total": "Total test count",
    "passed": "Passed test count",
    "failed": "Failed test count",
    "pass_rate": "Pass percentage",
    "avg_time": "Average execution time",
    "total_time": "Total execution time",
    "enhancements": {
      "cache_capable": "Tests with cache",
      "preaggregate_used": "Tests using pre-aggregation",
      "layered_loading": "Tests with layered loading",
      "freshness_tracking": "Tests with freshness tracking"
    }
  },
  "results": [
    {
      "test_name": "Test name",
      "scenario_id": "Scenario ID",
      "passed": true/false,
      "execution_time": "Time in seconds",
      "result": {},
      "expected": {},
      "validation_details": {}
    }
  ]
}
```

## Regenerating Results

To regenerate results, run:

**Windows:**
```bash
cd ..
run_all.bat
```

**Linux/Mac:**
```bash
cd ..
./run_all.sh
```
