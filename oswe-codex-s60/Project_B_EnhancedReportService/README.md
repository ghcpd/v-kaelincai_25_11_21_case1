# Project B – Enhanced Report Service

Optimized operational KPI reporting service demonstrating enhancements in loading, interaction, freshness, and exports.

## Features
- Layered loading: core KPIs then dimension slices
- Pre-aggregation simulation (day/week/month; region/channel/campaign)
- In-memory caching for slices
- Incremental freshness metadata (last sync, in-progress flag)
- Smart column configuration (visibility/order)
- Concurrency control (cost-based throttling & circuit breaker)
- Asynchronous export queue for large exports
- Metric explanation metadata

## Project Structure
- `src/service.py` – Enhanced service implementation
- `tests/` – Scenario-driven tests using `test_scenarios.json`
- `logs/` – Test logs (`log_post.txt`)
- `results/` – Test results (`results_post.json`)
- `requirements.txt` – Python dependencies
- `setup.sh` – Create & install virtualenv
- `run_tests.sh` – Run tests and produce outputs

## Setup
```bash
cd Project_B_EnhancedReportService
bash setup.sh
```

## Run Tests
```bash
cd Project_B_EnhancedReportService
bash run_tests.sh
```

## Notes
- Tests load `../test_scenarios.json` from the repository root.
- Latency and concurrency are simulated deterministically for repeatable tests.
