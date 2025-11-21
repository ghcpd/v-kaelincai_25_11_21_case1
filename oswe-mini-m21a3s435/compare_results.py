import json
from pathlib import Path
root = Path(__file__).resolve().parent
pre = root / 'Project_A_BaselineReportService' / 'results' / 'results_pre.json'
post = root / 'Project_B_EnhancedReportService' / 'results' / 'results_post.json'
# fallback if runners wrote to root results folder
if not pre.exists():
    pre = root / 'results' / 'results_pre.json'
if not post.exists():
    post = root / 'results' / 'results_post.json'
out_dir = root / 'results'
out_dir.mkdir(exist_ok=True)

with open(pre) as f:
    predata = json.load(f)
with open(post) as f:
    postdata = json.load(f)

scenarios_pre = {s['id']: s for s in predata.get('scenarios', [])}
scenarios_post = {s['id']: s for s in postdata.get('scenarios', [])}

rows = []
passed_pre = 0
passed_post = 0
cache_hits_pre = 0
cache_hits_post = 0
pre_latencies = []
post_latencies = []

for sid in sorted(set(list(scenarios_pre.keys()) + list(scenarios_post.keys()))):
    p = scenarios_pre.get(sid)
    q = scenarios_post.get(sid)
    if p:
        p_out = p['output']
        p_latency = p_out.get('latency_ms', p.get('measured_latency_ms', 0))
        p_pass = p.get('pass', False)
        if p_out.get('cache_hit'):
            cache_hits_pre += 1
        pre_latencies.append(p_latency)
    else:
        p_latency = None
        p_pass = None
    if q:
        q_out = q['output']
        # enhanced stores core and dims
        core = q_out.get('core')
        dims = q_out.get('dims')
        if core and dims:
            q_latency = (core.get('latency_ms',0) + dims.get('latency_ms',0))
        else:
            q_latency = q.get('measured_runtime_ms',0)
        q_pass = q.get('pass', False)
        # count cache hit if core had cache_hit
        if core and core.get('cache_hit'):
            cache_hits_post += 1
        post_latencies.append(q_latency)
    else:
        q_latency = None
        q_pass = None

    rows.append({'id': sid, 'pre_latency_ms': p_latency, 'post_latency_ms': q_latency, 'pre_pass':p_pass, 'post_pass':q_pass})
    if p_pass:
        passed_pre += 1
    if q_pass:
        passed_post += 1

avg_pre = sum(pre_latencies)/len(pre_latencies) if pre_latencies else 0
avg_post = sum(post_latencies)/len(post_latencies) if post_latencies else 0
latency_improvement = (avg_pre - avg_post) / avg_pre if avg_pre else 0
cache_hit_rate_pre = cache_hits_pre / len(pre_latencies) if pre_latencies else 0
cache_hit_rate_post = cache_hits_post / len(post_latencies) if post_latencies else 0

report = f"# Compare Report\n\nTotal scenarios: {len(rows)}\n\nBaseline passed: {passed_pre}/{len(rows)}\nEnhanced passed: {passed_post}/{len(rows)}\n\nAverage latency baseline: {avg_pre:.1f} ms\nAverage latency enhanced: {avg_post:.1f} ms\nLatency improvement: {latency_improvement*100:.1f}%\n\nCache hit rate baseline: {cache_hit_rate_pre*100:.1f}%\nCache hit rate enhanced: {cache_hit_rate_post*100:.1f}%\n\n## Per-scenario\n\n" 

for r in rows:
    report += f"- ID {r['id']}: pre={r['pre_latency_ms']}ms post={r['post_latency_ms']}ms pre_pass={r['pre_pass']} post_pass={r['post_pass']}\n"

with open(out_dir / 'compare_report.md', 'w') as f:
    f.write(report)

# save aggregated results
with open(out_dir / 'results_pre.json', 'w') as f:
    json.dump(predata, f, indent=2)
with open(out_dir / 'results_post.json', 'w') as f:
    json.dump(postdata, f, indent=2)

print('Comparison finished. Outputs in', out_dir)
