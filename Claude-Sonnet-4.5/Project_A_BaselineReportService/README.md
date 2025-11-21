# Project A - Baseline Report Service

## Overview

This is the baseline implementation of the operational reporting service with the following characteristics:

- **Single heavy endpoint**: All data fetched in one monolithic call
- **No layered loading**: Core KPIs and dimensions loaded together
- **No pre-aggregation**: Direct queries without OLAP optimization
- **No incremental freshness**: No tracking of data completeness
- **Synchronous-only export**: Export blocks until complete
- **No concurrency control**: No rate limiting or circuit breaking

## Known Issues

1. **High latency**: First load P95 ≈ 4.2s
2. **Full-page reloads**: Multi-dimensional slicing requires complete re-query
3. **Limited export**: Only static full-page Excel exports
4. **Peak-hour degradation**: High-concurrency periods cause timeouts
5. **Data freshness**: Early-morning users see incomplete data

## Project Structure

```
Project_A_BaselineReportService/
├── src/
│   └── baseline_service.py          # Main service implementation
├── tests/
│   └── test_baseline.py              # Test suite
├── results/                          # Test results (generated)
├── logs/                             # Test logs (generated)
├── requirements.txt                  # Python dependencies
├── setup.sh / setup.bat              # Environment setup
├── run_tests.sh / run_tests.bat      # Test execution
└── README.md                         # This file
```

## Setup

### Windows

```bash
setup.bat
```

### Linux/Mac

```bash
chmod +x setup.sh
./setup.sh
```

## Running Tests

### Windows

```bash
run_tests.bat
```

### Linux/Mac

```bash
chmod +x run_tests.sh
./run_tests.sh
```

## Test Results

After running tests, results are saved to:

- `results/results_pre.json` - Detailed test results with metrics
- `logs/log_pre.txt` - Test execution logs

## API Reference

### `get_report(date_range, granularity, dimensions, filters)`

Fetches complete report with all data in one call.

**Parameters:**
- `date_range` (str): Date range for the report
- `granularity` (str): Time granularity (daily/weekly/monthly)
- `dimensions` (dict): Dimension breakdown (region/channel/campaign)
- `filters` (dict): Filter conditions

**Returns:**
- Complete report with metrics, dimension breakdowns, and metadata

### `export_report(date_range, granularity, dimensions, format)`

Synchronously exports report data.

**Parameters:**
- `date_range` (str): Date range for export
- `granularity` (str): Time granularity
- `dimensions` (dict): Dimensions to include
- `format` (str): Export format (excel/csv)

**Returns:**
- Export result with file path and metadata

## Limitations

- All data loaded in single heavy query
- No caching mechanism
- No optimization for multi-dimensional slicing
- Synchronous operations only
- No data freshness tracking
- No concurrency controls
