import json
import os
import time
from pathlib import Path
from src.service import BaselineReportService

ROOT = Path(__file__).resolve().parents[2]
SCENARIO_FILE = ROOT / 'test_scenarios.json'
RESULTS_DIR = ROOT / 'results'
LOG_FILE = ROOT / 'logs' / 'log_pre.txt'

os.makedirs(RESULTS_DIR, exist_ok=True)
os.makedirs(ROOT / 'logs', exist_ok=True)


def run_scenario(svc, scenario):
    mode = scenario.get('mode', 'full')
    state = scenario.get('initial_state', {})
    svc.state.update(state)

    out = {}
    if mode == 'full':
        out = svc.request_full_report(scenario.get('query', {}))
    elif mode == 'core_then_dim':
        # baseline only has a single full-page endpoint; simulate layered by calling full twice
        core = svc.request_full_report(scenario.get('query', {}))
        dims = svc.request_full_report(scenario.get('query', {}))
        out = {'core': core, 'dims': dims}
    elif mode == 'export':
        out = svc.export(scenario.get('query', {}))
    else:
        out = {'status':'error','errors':['unknown mode']}
    return out


def main():
    with open(SCENARIO_FILE) as f:
        scenarios = json.load(f)

    results = []
    passed = 0
    for s in scenarios:
        svc = BaselineReportService(backend_state=s.get('initial_state', {}))
        start = time.time()
        out = run_scenario(svc, s)
        duration = int((time.time() - start)*1000)

        exp = s.get('expected_pre', s.get('expected', {}))
        # if output contains layered responses, use core for metric checks
        core_out = out.get('core') if isinstance(out, dict) and 'core' in out else out
        measured_latency = core_out.get('latency_ms', duration) if isinstance(core_out, dict) else duration
        scenario_result = {'id': s['id'], 'name': s['name'], 'expected': exp, 'output': out, 'measured_latency_ms': measured_latency}

        # Basic validation
        ok = True
        exp = s.get('expected_pre', s.get('expected', {}))
        if exp.get('expect_cache_hit') is not None:
            ok = ok and (core_out.get('cache_hit', False) == exp.get('expect_cache_hit'))
        if exp.get('expect_preaggregated') is not None:
            ok = ok and (core_out.get('pre_aggregated', False) == exp.get('expect_preaggregated'))
        if exp.get('expect_status'):
            # allow either top level or core status
            status = out.get('status') if isinstance(out, dict) and 'status' in out else core_out.get('status') if isinstance(core_out, dict) else None
            ok = ok and (status == exp.get('expect_status'))

        scenario_result['pass'] = ok
        if ok:
            passed += 1
        results.append(scenario_result)

    # metrics
    metrics = {'total': len(scenarios), 'passed': passed, 'failed': len(scenarios)-passed}

    with open(RESULTS_DIR / 'results_pre.json', 'w') as f:
        json.dump({'metrics':metrics,'scenarios':results}, f, indent=2)

    with open(LOG_FILE, 'w') as f:
        f.write(f"Baseline test run: {passed}/{len(scenarios)} passed\n")

    print(f"Baseline tests finished: {passed}/{len(scenarios)} passed. Results in {RESULTS_DIR}")


if __name__ == '__main__':
    main()
