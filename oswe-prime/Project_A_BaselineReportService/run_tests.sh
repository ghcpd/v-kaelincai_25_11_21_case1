#!/usr/bin/env bash
set -e
. .venv/Scripts/activate
python -m pip install -r requirements.txt
mkdir -p logs
python tests/test_baseline.py | tee logs/log_pre.txt
