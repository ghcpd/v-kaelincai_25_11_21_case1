import time
import json
import os
import sys
# ensure project root is in path so `src` can be imported when running tests directly
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), '..')))
from src.service import BaselineReportService

SERVICE = BaselineReportService()

def run_scenario(scenario):
    # Simulate calls according to scenario and the baseline behavior
    if scenario['action'] == 'core_then_detail':
        # baseline cannot do layered loading, so two full calls
        try:
            start = time.time()
            res1 = SERVICE.get_report(start_date=scenario.get('start_date'), end_date=scenario.get('end_date'), dimensions=scenario.get('dimensions'), granularity=scenario.get('granularity'), simulate_peak=scenario.get('simulate_peak', False), query_id=scenario.get('id'))
            t1 = time.time()-start
            start = time.time()
            res2 = SERVICE.get_report(start_date=scenario.get('start_date'), end_date=scenario.get('end_date'), dimensions=scenario.get('dimensions'), granularity=scenario.get('granularity'), simulate_peak=scenario.get('simulate_peak', False), query_id=scenario.get('id'))
            t2 = time.time()-start
            return {'status': 'ok', 'elapsed': (t1+t2)/2.0, 't1': t1, 't2': t2, 'response': res1}
        except Exception as e:
            return {'status': 'error', 'error': str(e)}

    elif scenario['action'] == 'high_cost_peak':
        try:
            start = time.time()
            res = SERVICE.get_report(start_date=scenario.get('start_date'), end_date=scenario.get('end_date'), dimensions=scenario.get('dimensions'), granularity=scenario.get('granularity'), simulate_peak=True, query_id=scenario.get('id'))
            elapsed = time.time() - start
            return {'status': 'ok', 'elapsed': elapsed, 'response': res}
        except Exception as e:
            return {'status': 'error', 'error': str(e)}

    elif scenario['action'] == 'early_morning_incomplete':
        # baseline does not implement freshness, return placeholder
        try:
            start = time.time()
            res = SERVICE.get_report(start_date=scenario.get('start_date'), end_date=scenario.get('end_date'), dimensions=scenario.get('dimensions'), granularity=scenario.get('granularity'), query_id=scenario.get('id'))
            elapsed = time.time() - start
            res['meta']['freshness'] = {'last_full_sync': None, 'last_incremental_sync': None, 'in_progress_incremental': False}
            return {'status': 'ok', 'elapsed': elapsed, 'response': res}
        except Exception as e:
            return {'status': 'error', 'error': str(e)}

    elif scenario['action'] == 'complex_slicing':
        # baseline will try and return full set
        try:
            start = time.time()
            res = SERVICE.get_report(start_date=scenario.get('start_date'), end_date=scenario.get('end_date'), dimensions=scenario.get('dimensions'), granularity=scenario.get('granularity'))
            elapsed = time.time() - start
            return {'status': 'ok', 'elapsed': elapsed, 'rows': res['meta']['fetched_rows']}
        except Exception as e:
            return {'status': 'error', 'error': str(e)}

    elif scenario['action'] == 'malformed_input':
        try:
            SERVICE.get_report(start_date=scenario.get('start_date'), end_date=scenario.get('end_date'), dimensions=scenario.get('dimensions'), granularity=scenario.get('granularity'))
            return {'status': 'error', 'message': 'expected failure not thrown'}
        except Exception as e:
            return {'status': 'ok', 'error_handled': str(e)}

    elif scenario['action'] == 'export_behavior':
        try:
            start = time.time()
            res = SERVICE.export_report_sync(start_date=scenario.get('start_date'), end_date=scenario.get('end_date'))
            elapsed = time.time() - start
            return {'status': 'ok', 'export': res}
        except Exception as e:
            return {'status': 'error', 'error': str(e)}

    elif scenario['action'] == 'pre_agg_vs_raw':
        # baseline doesn't have pre-agg, so raw vs raw
        start = time.time()
        res_a = SERVICE.get_report(start_date=scenario.get('start_date'), end_date=scenario.get('end_date'), dimensions=scenario.get('dimensions'), granularity=scenario.get('granularity'))
        a_time = time.time() - start
        start = time.time()
        res_b = SERVICE.get_report(start_date=scenario.get('start_date'), end_date=scenario.get('end_date'), dimensions=scenario.get('dimensions'), granularity=scenario.get('granularity'))
        b_time = time.time() - start
        avg_time = (a_time + b_time) / 2.0
        # compare numeric equality, ensure boolean
        equal = (res_a.get('response', {}).get('metrics') == res_b.get('response', {}).get('metrics')) if 'response' in res_a or 'response' in res_b else False
        return {'status': 'ok', 'a_time': a_time, 'b_time': b_time, 'elapsed': avg_time, 'equal': equal}

    else:
        return {'status': 'unknown_action'}

if __name__ == '__main__':
    # Load scenarios
    base = os.path.normpath(os.path.join(os.path.dirname(__file__), '../../shared'))
    scen_file = os.path.join(base, 'test_scenarios.json')
    with open(scen_file, 'r') as f:
        scenarios = json.load(f)

    results = []
    for sc in scenarios:
        out = run_scenario(sc)
        results.append({'id': sc['id'], 'name': sc['name'], 'result': out})

    out_path = os.path.normpath(os.path.join(os.path.dirname(__file__), '../results/results_pre.json'))
    with open(out_path, 'w') as f:
        json.dump(results, f, indent=2)
    print('Baseline tests finished, results written to', out_path)
