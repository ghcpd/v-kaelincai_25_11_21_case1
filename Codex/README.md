# Operational Reporting Enhancement Comparison

This workspace contains two standalone Python projects that simulate the before/after behavior of an operational KPI reporting service. Project A mirrors the baseline monolithic implementation, while Project B introduces layered loading, caching, pre-aggregation, freshness tracking, concurrency control, and asynchronous exports. A shared scenario harness validates correctness, robustness, and performance expectations.

## Repository Layout

- `Project_A_BaselineReportService/`: Legacy reference implementation with a heavyweight single-endpoint workflow.
- `Project_B_EnhancedReportService/`: Optimized service implementing layered data loading and export queueing.
- `shared/`: Shared scenario harness that loads `test_scenarios.json` and executes both services.
- `test_scenarios.json`: Five structured scenarios covering normal flows, peak-load throttling, freshness tracking, complex slicing with exports, and malformed input handling.
- `run_all.sh`: Convenience runner that executes both projects and produces the consolidated `compare_report.md` under the repo root.
- `aggregate_results.py`: Aggregates test artifacts and builds the comparison report.

## Environment Setup

Each project keeps its own virtual environment. From the repository root run:

```bash
./Project_A_BaselineReportService/setup.sh
./Project_B_EnhancedReportService/setup.sh
```

Both setup scripts create `.venv` under the respective folders and install the requirements (standard library only, the file exists for reproducibility).

## Running Tests

Run tests for an individual project:

```bash
./Project_A_BaselineReportService/run_tests.sh
./Project_B_EnhancedReportService/run_tests.sh
```

To execute both suites, collect logs, and build the comparison report in one step:

```bash
./run_all.sh
```

After running, inspect:

- `Project_*/results/results_pre.json` / `results_post.json` for machine-readable outcomes.
- `Project_*/logs/log_pre.txt` / `log_post.txt` for textual logs.
- `results/` for aggregated artifacts copied by `aggregate_results.py`.
- `compare_report.md` for the before/after analysis (latency, cache hits, concurrency, freshness, and export behavior).

## Test Scenario Reference

1. **normal_flow_daily_core_then_dimension** – Validates layered loading: baseline reloads full slices whereas the enhanced service initializes core KPIs via pre-aggregation and serves dimension tiles locally.
2. **peak_load_costly_dimension** – Simulates 10:00–11:00 traffic spikes. Baseline times out; the enhanced service triggers cost-based throttling and opens the circuit to protect shared resources.
3. **early_morning_incomplete_data** – Models incremental refresh windows. The enhanced service surfaces freshness metadata (`in_progress`, ETA) while the baseline silently returns stale data.
4. **complex_slicing_with_async_export** – Exercises nested filters, cache re-use, and asynchronous export queueing. Polling demonstrates task lifecycle tracking that the baseline lacks.
5. **malformed_input_rejected** – Feeds malformed payloads (bad time ranges, non-string dimensions). Enhanced validation produces structured errors and edge flags while the baseline fails generically.

Each scenario specifies: initial backend state (cache warm/cold, peak load, freshness lag), request steps (core/dimension/export actions), and expected behaviors for pre/post implementations (latency ceilings, cache hits, pre-aggregation usage, circuit breaking, freshness indicators, export modes, and error handling).

## Reading Results

The JSON summaries include:

- Scenario-level pass/fail with captured edge-case flags and issues.
- Aggregated metrics: average latency, cache-hit rate, pre-aggregation rate, edge-case coverage, and comparison deltas (latency improvement, cache gain, error delta).
- Logs highlight detailed issues when expectations fail.

`compare_report.md` consolidates latency improvements, cache hit gains, edge-case coverage, concurrency behavior, freshness tracking, and export handling differences with a pass/fail matrix for all five scenarios.

## Common Pitfalls & Limitations

- Over-fetching dimensions: The baseline service always reloads heavy slices, resulting in repeated 4–5s responses. Enhanced caching plus virtualization mitigates this.
- When pre-aggregation is unavailable (unsupported dimensions or filters), the enhanced service gracefully falls back to raw scans while keeping cache keys consistent. The scenarios ensure both code paths are exercised.
- Freshness metadata must be propagated; missing fields or stale timestamps will fail the early-morning scenario.
- Rate-limit thresholds are simulated; misconfigured thresholds would cause the concurrency test to oscillate between throttling and runaway cost.
- Export tasks should never block interactive requests. The enhanced queue accepts large jobs asynchronously; baseline synchronous exports are intentionally slow and block poll attempts.
- Limitations: Both data sources and OLAP layers are simulated in Python. Latency values are modeled, not measured, and the concurrency controller approximates cost-based gating rather than implementing actual distributed locking.
