import json
import os
import sys

# Simple aggregator for baseline vs enhanced results
ROOT = os.path.dirname(os.path.dirname(__file__))

pre_path = os.path.join(ROOT, 'Project_A_BaselineReportService/results/results_pre.json')
post_path = os.path.join(ROOT, 'Project_B_EnhancedReportService/results/results_post.json')

with open(pre_path, 'r') as f:
    pre = json.load(f)
with open(post_path, 'r') as f:
    post = json.load(f)

# Map by scenario id
pre_by_id = {s['id']: s for s in pre}
post_by_id = {s['id']: s for s in post}

results = []
passes = 0
fails = 0
improvements = []
pre_latencies = []
post_latencies = []
errors_pre = 0
errors_post = 0
edge_cases_covered = 0
post_cache_hits = 0
post_cache_checks = 0

for sid, pre_s in pre_by_id.items():
    p = pre_s['result']
    post_s = post_by_id.get(sid)
    if not post_s:
        fails += 1
        results.append({'id': sid, 'status': 'missing_post'})
        continue
    q = post_s['result']
    # Evaluate: latency improvement if both have elapsed/core_time
    pre_latency = p.get('elapsed') or p.get('core_time') or p.get('t1') or None
    post_latency = q.get('elapsed') or q.get('core_time') or q.get('core_time') or None
    if pre_latency is None or post_latency is None:
        delta = None
    else:
        delta = pre_latency - post_latency

    # Evaluate scenario-specific pass conditions first
    status = 'fail'
    # 1) Error handling check: if error_handled present in either result -> PASS
    if 'error_handled' in p or 'error_handled' in q or p.get('status') == 'error_expected' or q.get('status') == 'error_expected':
        status = 'pass'
    # 2) Export behavior: both pre and post implement exports (pre returns export, post returns async or sync)
    elif sid == 's6':
        pre_export = 'export' in p
        post_async_done = isinstance(q.get('async'), dict) and q['async'].get('status') == 'done'
        post_has_sync = 'sync' in q
        if pre_export and (post_async_done or post_has_sync):
            status = 'pass'
    # 3) Pre-aggregation vs raw: compare metrics or equal flag
    elif sid == 's7':
        post_equal = q.get('equal')
        pre_equal = p.get('equal')
        # If equal is boolean and True -> pass; else compare metrics
        if post_equal is True or pre_equal is True:
            status = 'pass'
        else:
            pre_metrics = p.get('response', {}).get('metrics') if isinstance(p.get('response'), dict) else None
            post_metrics = q.get('pre') or q.get('raw') or q.get('pre')
            if pre_metrics and post_metrics and pre_metrics == post_metrics:
                status = 'pass'
    # 4) Fallback: latency improvement
    elif delta is not None and delta >= 0:
        status = 'pass'
    # update counters
    if status == 'pass':
        passes += 1
    else:
        fails += 1

    results.append({
        'id': sid,
        'pass_fail': status,
        'pre_latency': pre_latency,
        'post_latency': post_latency,
        'latency_delta': delta,
        'pre_result': p,
        'post_result': q
    })
    # accumulate metrics
    if pre_latency is not None:
        pre_latencies.append(pre_latency)
    if post_latency is not None:
        post_latencies.append(post_latency)
    if p.get('status') == 'error' or (p.get('response') and p['response'].get('status') == 'error'):
        errors_pre += 1
    if q.get('status') == 'error' or (q.get('response') and q['response'].get('status') == 'error'):
        errors_post += 1
    # edge-case coverage detection
    if 'error_handled' in p or 'error_handled' in q or p.get('status') == 'error' or q.get('status') == 'error' or p.get('status') == 'error_expected' or q.get('status') == 'error_expected':
        edge_cases_covered += 1
    if q.get('cache_hit_core') is not None:
        post_cache_checks += 1
        if q.get('cache_hit_core'):
            post_cache_hits += 1

# Write compare_report
out_dir = os.path.join(ROOT, 'results')
if not os.path.exists(out_dir):
    os.makedirs(out_dir)

compare_md = os.path.join(out_dir, 'compare_report.md')
with open(compare_md, 'w') as f:
    f.write('# Compare Report\n\n')
    f.write(f'*Scenarios executed: {len(results)}*\n')
    f.write(f'*Passed: {passes}*\n')
    f.write(f'*Failed: {fails}*\n\n')
    # summary details (computed below)
    pre_avg = None
    post_avg = None
    if pre_latencies:
        pre_avg = sum(pre_latencies)/len(pre_latencies)
    if post_latencies:
        post_avg = sum(post_latencies)/len(post_latencies)
    f.write(f'*Average pre latency: {pre_avg}*\n')
    f.write(f'*Average post latency: {post_avg}*\n')
    f.write(f'*Pre errors: {errors_pre}*  *Post errors: {errors_post}*\n')
    f.write(f'*Post cache hit rate: {post_cache_hits}/{post_cache_checks} ({(post_cache_hits/post_cache_checks) if post_cache_checks else 0})*\n\n')
    f.write('## Detailed per-scenario\n\n')
    for r in results:
        f.write(f"### {r['id']} - {r.get('pass_fail', 'N/A')}\n")
        f.write(f"Pre latency: {r['pre_latency']}\n\n")
        f.write(f"Post latency: {r['post_latency']}\n\n")
        f.write(f"Latency delta: {r['latency_delta']}\n\n")
        # show any flags
        if r['pre_result'].get('status') == 'error' or r['post_result'].get('status') == 'error':
            f.write('Possible error in scenario - see logs.\n')
        f.write('---\n')

# Save aggregated JSON results
with open(os.path.join(out_dir, 'aggregated_results.json'), 'w') as f:
    summary = {'total': len(results), 'passed': passes, 'failed': fails, 'pre_avg_latency': None, 'post_avg_latency': None, 'pre_errors': errors_pre, 'post_errors': errors_post, 'post_cache_hit_rate': None, 'latency_improvement_ratio': None}
    if pre_latencies:
        summary['pre_avg_latency'] = sum(pre_latencies) / len(pre_latencies)
    if post_latencies:
        summary['post_avg_latency'] = sum(post_latencies) / len(post_latencies)
    if post_cache_checks:
        summary['post_cache_hit_rate'] = post_cache_hits / post_cache_checks
    if summary['pre_avg_latency'] and summary['post_avg_latency']:
        summary['latency_improvement_ratio'] = (summary['pre_avg_latency'] - summary['post_avg_latency'])/summary['pre_avg_latency']
    summary['edge_cases_covered'] = edge_cases_covered
    json.dump({'summary': summary, 'details': results}, f, indent=2)

# copy raw results into results folder
import shutil
shutil.copy(pre_path, os.path.join(out_dir, 'results_pre.json'))
shutil.copy(post_path, os.path.join(out_dir, 'results_post.json'))
try:
    shutil.copy(os.path.join(ROOT, 'Project_A_BaselineReportService', 'logs', 'log_pre.txt'), os.path.join(out_dir, 'log_pre.txt'))
except Exception:
    pass
try:
    shutil.copy(os.path.join(ROOT, 'Project_B_EnhancedReportService', 'logs', 'log_post.txt'), os.path.join(out_dir, 'log_post.txt'))
except Exception:
    pass

print('Aggregation completed. See results/compare_report.md')
