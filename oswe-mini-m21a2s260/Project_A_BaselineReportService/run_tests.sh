#!/bin/bash
set -e
python -m pip install -r requirements.txt
python -m pytest -q || true
python src/tests/test_service.py
echo "Baseline tests complete"
