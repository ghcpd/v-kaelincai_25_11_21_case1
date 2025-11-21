#!/usr/bin/env bash
set -e
python -m pytest -q --disable-warnings || true
python tests/test_runner.py
