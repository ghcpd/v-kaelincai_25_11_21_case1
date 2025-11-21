# Project A – Baseline Report Service

A monolithic operational KPI reporting service with a single heavy endpoint.

## Features
- Single `get_report` endpoint
- No layered loading, no pre-aggregation, no caching
- Synchronous export (limited to small payloads)
- Basic input validation

## Project Structure
- `src/service.py` – Baseline service implementation
- `tests/` – Scenario-driven tests using `test_scenarios.json`
- `logs/` – Test logs (`log_pre.txt`)
- `results/` – Test results (`results_pre.json`)
- `requirements.txt` – Python dependencies
- `setup.sh` – Create & install virtualenv
- `run_tests.sh` – Run tests and produce outputs

## Setup
```bash
cd Project_A_BaselineReportService
bash setup.sh
```

## Run Tests
```bash
cd Project_A_BaselineReportService
bash run_tests.sh
```

## Notes
- Tests load `../test_scenarios.json` from the repository root.
- Latency is simulated; no real database calls are made.
