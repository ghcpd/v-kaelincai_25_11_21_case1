# Operational Report Loading & Interaction Performance Optimization

This repository contains two implementations of a KPI reporting data service:

- `Project_A_BaselineReportService`: Monolithic baseline with a single heavy endpoint and synchronous export.
- `Project_B_EnhancedReportService`: Optimized service with layered loading, pre-aggregation simulation, caching, freshness tracking, concurrency control, smart columns, and asynchronous exports.

Shared artifacts:
- `test_scenarios.json` – Scenario definitions
- `run_all.sh` – One-command test executor
- `aggregate_results.py` – Aggregates results and generates `compare_report.md`
- `results/` – Aggregated outputs

## Scenario Explanations
1. **normal_flow**: Validates layered loading (core then dimensions) and cache hits.
2. **peak_load_concurrency_control**: Exercises cost-based throttling/circuit breaking under peak load.
3. **early_morning_freshness**: Ensures freshness metadata exposes incomplete incremental state.
4. **complex_slicing**: Tests nested filters with localized slicing and pre-aggregation fallback.
5. **malformed_input**: Confirms robust validation and error reporting.
6. **export_behavior_async**: Verifies large exports are handled asynchronously (enhanced) vs. baseline failure.

## Running Everything
```bash
bash run_all.sh
```

Outputs:
- `Project_A_BaselineReportService/results/results_pre.json`
- `Project_B_EnhancedReportService/results/results_post.json`
- `results/aggregate_summary.json`
- `compare_report.md`

## Notes
- Latency, caching, concurrency, and OLAP behaviors are simulated and deterministic.
- Scripts assume a POSIX shell (use Git Bash/WSL on Windows).
