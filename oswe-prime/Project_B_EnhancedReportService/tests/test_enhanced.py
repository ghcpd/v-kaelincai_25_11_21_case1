import time
import json
import os
import sys
import threading
# ensure project root is in path so `src` can be imported when running tests directly
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(__file__), '..')))
from src.service import EnhancedReportService, CircuitBreakerError

S = EnhancedReportService()


def run_scenario(scenario):
    out = {'id': scenario['id'], 'name': scenario['name'], 'result': None}
    try:
        if scenario['action'] == 'core_then_detail':
            start = time.time()
            core = S.get_core_kpis(start_date=scenario.get('start_date'), end_date=scenario.get('end_date'), granularity=scenario.get('granularity'))
            core_time = time.time() - start
            # repeat to test cache hit
            start = time.time()
            core2 = S.get_core_kpis(start_date=scenario.get('start_date'), end_date=scenario.get('end_date'), granularity=scenario.get('granularity'))
            core2_time = time.time() - start
            # follow-up dimension details
            start = time.time()
            detail = S.get_dimension_details(scenario['dimensions'][0])
            detail_time = time.time() - start
            out['result'] = {
                'status':'ok', 'metrics': core['metrics'], 'core_time': core_time, 'core2_time': core2_time,
                'detail_time': detail_time, 'cache_hit_core': core2.get('cache_hit', False), 'cache_hit_detail': detail.get('cache_hit', False)}

        elif scenario['action'] == 'high_cost_peak':
            # Simulate many high cost requests
            # simulate peak behaviour by running many high cost tasks that should trip circuit
            for i in range(6):
                try:
                    S._simulate_peak_concurrency()
                except Exception:
                    pass
            try:
                start = time.time()
                res = S.get_dimension_details('region', granularity='day')
                elapsed = time.time() - start
                out['result'] = {'status': 'ok', 'elapsed': elapsed, 'res': res}
            except CircuitBreakerError as e:
                out['result'] = {'status':'circuit_open', 'error': str(e)}

        elif scenario['action'] == 'early_morning_incomplete':
            # Freshness shows incremental in progress (simulate)
            S._freshness['in_progress_incremental'] = True
            start = time.time()
            core = S.get_core_kpis()
            core_elapsed = time.time() - start
            S._freshness['in_progress_incremental'] = False
            out['result'] = {'status': 'ok', 'metrics': core['metrics'], 'freshness': core['meta'], 'elapsed': core_elapsed}

        elif scenario['action'] == 'complex_slicing':
            # Nested deep filter - we will pass a nested filter (allowed) and ensure no crash
            start = time.time()
            core = S.get_core_kpis()
            nested_filter = {'region': {'or': ['NA', 'EU']}, 'channel': {'and': ['Search']}}
            detail = S.get_dimension_details('region', filter_by=nested_filter, granularity='day')
            elapsed = time.time() - start
            out['result'] = {'status': 'ok', 'elapsed': elapsed, 'rows': len(detail['rows'])}

        elif scenario['action'] == 'malformed_input':
            # pass a non-string dimension
            try:
                S.get_dimension_details(['not', 'a', 'string'])
                out['result'] = {'status': 'error_expected', 'error': 'no error thrown'}
            except Exception as e:
                out['result'] = {'status': 'ok', 'error_handled': str(e)}

        elif scenario['action'] == 'export_behavior':
            # small sync
            start = time.time()
            sync_res = S.export_report(rows=50)
            # large async
            async_res = S.export_report(rows=2000)
            sync_elapsed = time.time() - start
            # poll
            task_id = async_res['task_id']
            status = S.get_export_status(task_id)
            # wait until done
            while status['status'] != 'done':
                time.sleep(0.1)
                status = S.get_export_status(task_id)
            out['result'] = {'sync': sync_res, 'async': status, 'sync_elapsed': sync_elapsed, 'elapsed': sync_elapsed}

        elif scenario['action'] == 'pre_agg_vs_raw':
            # compare pre-aggregation vs raw
            start = time.time()
            pre = S.get_core_kpis(granularity=scenario.get('granularity'), use_pre_agg=True)
            pre_elapsed = time.time() - start
            start = time.time()
            raw = S.get_core_kpis(granularity=scenario.get('granularity'), use_pre_agg=False)
            raw_elapsed = time.time() - start
            # tolerant equality check (floating point rounding)
            pre_m = pre['metrics']
            raw_m = raw['metrics']
            equal_bool = (pre_m['impressions'] == raw_m['impressions'] and pre_m['clicks'] == raw_m['clicks'] and abs(pre_m['revenue'] - raw_m['revenue']) < 1e-6)
            out['result'] = {'pre': pre_m, 'raw': raw_m, 'equal': equal_bool}
            out['result']['pre_elapsed'] = pre_elapsed
            out['result']['raw_elapsed'] = raw_elapsed
        else:
            out['result'] = {'status': 'unknown_scenario'}

    except Exception as e:
        out['result'] = {'status': 'error', 'error': str(e)}

    return out


if __name__ == '__main__':
    base = os.path.normpath(os.path.join(os.path.dirname(__file__), '../../shared'))
    scen_file = os.path.join(base, 'test_scenarios.json')
    with open(scen_file, 'r') as f:
        scenarios = json.load(f)

    results = []
    for sc in scenarios:
        out = run_scenario(sc)
        results.append(out)

    out_path = os.path.normpath(os.path.join(os.path.dirname(__file__), '../results/results_post.json'))
    with open(out_path, 'w') as f:
        json.dump(results, f, indent=2)
    print('Enhanced tests finished, results written to', out_path)
