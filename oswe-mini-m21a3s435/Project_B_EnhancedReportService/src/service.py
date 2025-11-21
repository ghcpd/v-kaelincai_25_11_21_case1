import time
import uuid
import json
from typing import Dict, Any

class CircuitBreakerException(Exception):
    pass

class ExportTaskQueue:
    def __init__(self):
        # tasks: id -> {status, result, rows}
        self.tasks: Dict[str, Dict[str, Any]] = {}

    def create_task(self, rows, cost):
        tid = str(uuid.uuid4())
        # deterministically finish quickly for small sizes
        if rows < 2000:
            status = 'completed'
            result = {'rows': rows, 'content': f'export-{tid}.csv'}
        else:
            status = 'in_progress'
            result = None
        self.tasks[tid] = {'status': status, 'result': result, 'rows': rows, 'cost': cost}
        return tid

    def poll(self, tid):
        t = self.tasks.get(tid)
        if not t:
            return {'status':'error','errors':['task_not_found']}
        # move to complete deterministically
        if t['status'] == 'in_progress':
            t['status'] = 'completed'
            t['result'] = {'rows': t['rows'], 'content': f'export-{tid}.csv'}
        return {'status':t['status'],'result':t['result']}

class EnhancedReportService:
    def __init__(self, backend_state=None):
        # state: cache_warm, freshness_lag_minutes, peak_load, pre_agg_tables
        self.state = backend_state or {"cache_warm": False, "freshness_lag_minutes": 0, "peak_load": False}
        self.cache = {}  # simple in-memory cache for pre-aggregated results
        self.pre_agg_tables = self.state.get('pre_agg_tables', {('day','region'): True})
        self.export_queue = ExportTaskQueue()
        self.circuit_open = False
        self.active_cost = 0
        self.cost_threshold = 5000  # arbitrary

        # metadata for fields
        self.metric_tooltips = {
            'kpi_a': 'Total revenue after discounts',
            'kpi_b': 'Active conversions in period'
        }
        # if the backend state indicates the cache is warm, pre-populate some keys
        if self.state.get('cache_warm'):
            # seed core day no-dim
            k0 = ('core', 'day', json.dumps({}, sort_keys=True))
            self.cache[k0] = {'metrics': {'kpi_a': 1200, 'kpi_b': 300}, 'pre_aggregated': self.pre_agg_tables.get(('day', 'none'), False)}
            # seed core day with region dim (simulate warmed cache for some filters)
            k1 = ('core', 'day', json.dumps({'region': 'North'}, sort_keys=True))
            self.cache[k1] = {'metrics': {'kpi_a': 1200, 'kpi_b': 300}, 'pre_aggregated': self.pre_agg_tables.get(('day', 'region'), False)}

    def _estimate_cost(self, query):
        # cost scales with requested dimensions and filters
        dims = query.get('dimensions') or {}
        complexity = len(str(dims))
        base_cost = 1000
        cost = base_cost + complexity*50
        return cost

    def _use_pre_aggregation(self, query):
        granularity = query.get('time_granularity')
        dims = query.get('dimensions')
        key = (granularity, 'region' if dims and 'region' in dims else 'none')
        return self.pre_agg_tables.get(key, False)

    def _get_from_cache(self, key):
        return self.cache.get(key)

    def _store_in_cache(self, key, value):
        self.cache[key] = value

    def fetch_core_kpis(self, query):
        # fast path using pre-aggregation or cache
        if 'time_granularity' not in query:
            return {"status":"error","errors":["missing time_granularity"]}

        # build a stable, hashable cache key using JSON serialization of dimensions
        cache_key = ('core', query.get('time_granularity'), json.dumps(query.get('dimensions') or {}, sort_keys=True))
        cached = self._get_from_cache(cache_key) if self.state.get('cache_warm') else None
        if cached:
            return {"status":"ok","metrics":cached['metrics'],"latency_ms":50,"cache_hit":True,"pre_aggregated":cached.get('pre_aggregated',False),"metadata":{"tooltips":self.metric_tooltips}}

        # Check pre-agg
        preagg = self._use_pre_aggregation(query)
        latency_ms = 100 if preagg else 400
        # Slight penalty for peak
        if self.state.get('peak_load'):
            latency_ms += 500

        metrics = {'kpi_a': 1200 - self.state.get('freshness_lag_minutes',0), 'kpi_b': 300}
        result = {"status":"ok","metrics":metrics, "latency_ms":latency_ms, "cache_hit":False, "pre_aggregated":preagg, "metadata":{"tooltips":self.metric_tooltips}}
        # store pre-agg cache for later
        self._store_in_cache(cache_key, {'metrics':metrics, 'pre_aggregated':preagg})
        return result

    def fetch_dimension_details(self, query):
        # deferred granular dimension loading
        if 'time_granularity' not in query:
            return {"status":"error","errors":["missing time_granularity"]}

        cost = self._estimate_cost(query)
        # concurrency control: if too costly and peak, trigger circuit
        if self.state.get('peak_load') and cost > 2000:
            self.active_cost += cost
            if self.active_cost >= self.cost_threshold:
                self.circuit_open = True
            if self.circuit_open:
                return {"status":"error","edge_case_flags":{"circuit_open":True},"errors":["Too many heavy requests - try narrower filters or later"],"latency_ms":0}

        # simulate dimension fetch
        preagg = self._use_pre_aggregation(query)
        latency_ms = 150 if preagg else 800
        if self.state.get('cache_warm'):
            latency_ms = int(latency_ms/3)

        # simulate partial early morning freshness
        incomplete = False
        if self.state.get('freshness_lag_minutes',0) > 0 and self.state.get('freshness_lag_minutes',0) < 180:
            incomplete = True

        dimensions = {'region':[{'name':'North','value':700},{'name':'South','value':500}], 'channel':[{'name':'Search','value':900}]}
        return {"status":"ok","dimensions":dimensions, "latency_ms":latency_ms, "cache_hit": self.state.get('cache_warm',False), "pre_aggregated": preagg, "freshness":{"last_sync":"rolling_incremental","freshness_lag_minutes":self.state.get('freshness_lag_minutes',0), 'in_progress': self.state.get('freshness_lag_minutes',0)>0}, "incomplete_data": incomplete}

    def export(self, query):
        if 'time_granularity' not in query:
            return {"status":"error","errors":["missing time_granularity"]}
        # estimate rows
        rows = 1000 + (len(str(query.get('dimensions') or {})) * 10)
        cost = self._estimate_cost(query)
        # small exports sync
        if rows < 2000:
            return {"status":"ok","export_type":"sync","rows":rows, "latency_ms": 100 + rows//2}
        # large exports queue async
        tid = self.export_queue.create_task(rows, cost)
        return {"status":"ok","export_type":"async","task_id":tid}

    def poll_export(self, task_id):
        return self.export_queue.poll(task_id)

    def configure_columns(self, columns):
        # columns: list of {name,visible,order}
        if not isinstance(columns, list):
            return {"status":"error","errors":["columns must be a list"]}
        # validate
        for c in columns:
            if 'name' not in c:
                return {"status":"error","errors":["column entries must have name"]}
        return {"status":"ok","columns":columns}
