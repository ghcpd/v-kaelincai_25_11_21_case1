#!/bin/bash
set -e
ROOT=$(pwd)
mkdir -p results

echo "Running Project A"
cd Project_A_BaselineReportService
bash run_tests.sh
cp results/results_pre.json ../results/results_pre.json || true
cp results/log_pre.txt ../results/log_pre.txt || true
cd "$ROOT"

echo "Running Project B"
cd Project_B_EnhancedReportService
bash run_tests.sh
cp results/results_post.json ../results/results_post.json || true
cp results/log_post.txt ../results/log_post.txt || true
cd "$ROOT"

python - << 'PY'
import json,sys
post = {}
pre = {}
try:
    pre = json.load(open('results/results_pre.json'))
except:
    pre = []
try:
    post = json.load(open('results/results_post.json'))
except:
    post = []

report = {
    'pre_count': len(pre),
    'post_count': len(post),
    'pre': pre,
    'post': post,
}
open('compare_report.md','w').write('# Compare Report\n\n' + json.dumps(report, indent=2))
print('compare_report.md generated')
PY

echo "Done"
