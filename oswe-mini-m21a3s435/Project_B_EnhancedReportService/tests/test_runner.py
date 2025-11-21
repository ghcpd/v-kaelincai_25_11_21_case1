import json
import os
import time
from pathlib import Path
from src.service import EnhancedReportService

ROOT = Path(__file__).resolve().parents[2]
SCENARIO_FILE = ROOT / 'test_scenarios.json'
RESULTS_DIR = ROOT / 'results'
LOG_FILE = ROOT / 'logs' / 'log_post.txt'

os.makedirs(RESULTS_DIR, exist_ok=True)
os.makedirs(ROOT / 'logs', exist_ok=True)


def run_scenario(svc, scenario):
    mode = scenario.get('mode', 'core_then_dim')
    state = scenario.get('initial_state', {})
    svc.state.update(state)

    outputs = {}
    if mode == 'core_then_dim':
        core = svc.fetch_core_kpis(scenario.get('query', {}))
        # then fetch dims
        dims = svc.fetch_dimension_details(scenario.get('query', {}))
        outputs = {'core': core, 'dims': dims}
    elif mode == 'export':
        outputs = {'export': svc.export(scenario.get('query', {}))}
        if outputs['export'].get('export_type') == 'async':
            # poll
            tid = outputs['export']['task_id']
            poll = svc.poll_export(tid)
            outputs['export']['polled'] = poll
    else:
        outputs = {'status':'error','errors':['unknown mode']}
    return outputs


def main():
    with open(SCENARIO_FILE) as f:
        scenarios = json.load(f)

    results = []
    passed = 0
    for s in scenarios:
        svc = EnhancedReportService(backend_state=s.get('initial_state', {}))
        start = time.time()
        out = run_scenario(svc, s)
        duration = int((time.time() - start)*1000)

        # evaluate expectations
        ok = True
        exp = s.get('expected_post', s.get('expected', {}))

        # check cache hit expectation (for core)
        core = out.get('core') or out.get('export')
        if exp.get('expect_cache_hit') is not None:
            # core might be nested
            ch = core.get('cache_hit', False) if isinstance(core, dict) else False
            ok = ok and (ch == exp.get('expect_cache_hit'))
        if exp.get('expect_preaggregated') is not None:
            pa = core.get('pre_aggregated', False) if isinstance(core, dict) else False
            ok = ok and (pa == exp.get('expect_preaggregated'))
        if exp.get('expect_status'):
            # check top-level status across outputs
            statuses = []
            def gather(o):
                if isinstance(o, dict):
                    if 'status' in o:
                        statuses.append(o['status'])
                    for v in o.values():
                        gather(v)
            gather(out)
            ok = ok and (exp.get('expect_status') in statuses)

        # circuit breaker expectation
        if exp.get('expect_circuit_open') is not None:
            # look into dims output
            dims = out.get('dims', {})
            co = False
            if isinstance(dims, dict):
                co = dims.get('edge_case_flags', {}).get('circuit_open', False)
            ok = ok and (co == exp.get('expect_circuit_open'))

        result_entry = {'id': s['id'], 'name': s['name'], 'expected': exp, 'output': out, 'measured_runtime_ms': duration, 'pass': ok}
        if ok:
            passed += 1
        results.append(result_entry)

    metrics = {'total': len(scenarios), 'passed': passed, 'failed': len(scenarios)-passed}
    with open(RESULTS_DIR / 'results_post.json', 'w') as f:
        json.dump({'metrics':metrics,'scenarios':results}, f, indent=2)

    with open(LOG_FILE, 'w') as f:
        f.write(f"Enhanced test run: {passed}/{len(scenarios)} passed\n")

    print(f"Enhanced tests finished: {passed}/{len(scenarios)} passed. Results in {RESULTS_DIR}")


if __name__ == '__main__':
    main()
