#!/usr/bin/env bash
set -e
python -m pytest -q --disable-warnings || true
# Run the simple test runner so results go to results/
python tests/test_runner.py
