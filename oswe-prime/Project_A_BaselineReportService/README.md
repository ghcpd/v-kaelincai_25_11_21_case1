# Project_A_BaselineReportService

A simple monolithic baseline reporting service simulation.

Structure:
- src/ - contains the service implementation
- tests/ - contains an entrypoint that runs scenarios
- results/ - test outputs

Setup:
1. Run `setup.sh` to create venv and install deps
2. Run `run_tests.sh` to execute the scenarios

Limitations: This baseline service implements synchronous heavy queries with no caching, no pre-aggregation, no layered loading, and synchronous exports only.
 
Scenarios implemented (subset):
- `daily_core_then_detail` (baseline will perform two full load calls to simulate layered request)
- `high_cost_peak_load` (simulate heavy query during peak hours)
- `early_morning_incomplete` (baseline does not support freshness; will return placeholder)
- `complex_slicing` (baseline returns full fetch without optimizations)
- `malformed_input` (baseline should raise on invalid input)
- `export_behavior` (synchronous-only export)
