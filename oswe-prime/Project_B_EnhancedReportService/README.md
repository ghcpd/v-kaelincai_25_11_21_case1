# Project_B_EnhancedReportService

The enhanced report service implementing Layered Loading, Pre-aggregation, Caching, Incremental freshness, Smart columns, Concurrency control, and async export queue.

Structure:
- src/ - service implementation
- tests/ - scenarios runner
- results/ - output results

Setup:
1. Run `setup.sh` to create venv and install deps
2. Run `run_tests.sh` to run the enhanced tests

Notes: This service simulates OLAP pre-aggregation and concurrency behavior in-process. It is not a production-grade OLAP engine, but includes the required behaviors for evaluation.
 
Scenarios implemented:
- `daily_core_then_detail`: tests layered loading and cache hit for core KPIs
- `high_cost_peak_load`: simulates peak and circuit breaking
- `early_morning_incomplete`: checks freshness/in-progress incremental
- `complex_slicing`: deep nested filters
- `malformed_input`: ensures proper error handling
- `export_behavior`: tests synchronous vs asynchronous exports
- `pre_aggregation_compare`: validates pre-aggregation vs raw equality

Metrics generated: results are written to `results/results_post.json` and logs to `logs/log_post.txt`.
