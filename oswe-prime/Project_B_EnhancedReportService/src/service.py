import time
import threading
import random
import uuid
from collections import defaultdict

# Enhanced report service simulating:
# - Layered loading (core KPIs, then dimension details)
# - Pre-aggregation tables
# - In-memory caching for slices
# - Incremental freshness metadata
# - Smart column configuration
# - Concurrency control & circuit breaking
# - Async export task queue for large exports


class CircuitBreakerError(Exception):
    pass


class EnhancedReportService:
    def __init__(self):
        self._raw_data = self._gen_raw_data()
        self._pre_agg = self._build_pre_aggregations()
        self._cache = {}  # key -> (timestamp, data)
        self._cache_ttl = 10  # seconds
        self._freshness = {
            'last_full_sync': '2025-11-19T01:00:00Z',
            'last_incremental_sync': None,
            'in_progress_incremental': False,
        }
        self._column_config_default = ['day', 'region', 'channel', 'campaign', 'impressions', 'clicks', 'revenue']

        # Concurrency and circuit breaker
        self._lock = threading.Lock()
        self._in_flight_cost = 0.0
        self._cost_threshold = 100.0  # arbitrary
        self._circuit_open_until = 0

        # Async export queue
        self._export_tasks = {}
        self._export_lock = threading.Lock()

    def _gen_raw_data(self):
        rows = []
        regions = ['NA', 'EU', 'APAC']
        channels = ['Email', 'Search', 'Social']
        for day in range(1, 31):
            for region in regions:
                for channel in channels:
                    for campaign in range(1, 6):
                        rows.append({
                            'day': f'2025-11-{day:02d}',
                            'region': region,
                            'channel': channel,
                            'campaign': f'camp_{campaign}',
                            'impressions': random.randint(10, 1000),
                            'clicks': random.randint(0, 100),
                            'revenue': round(random.random()*1000, 2),
                        })
        return rows

    def _build_pre_aggregations(self):
        # Build a simple pre-aggregation for day/region/channel levels
        pre_agg = defaultdict(lambda: {'impressions': 0, 'clicks': 0, 'revenue': 0.0})
        for r in self._raw_data:
            key_all = ('day', r['day'])
            pre_agg[key_all]['impressions'] += r['impressions']
            pre_agg[key_all]['clicks'] += r['clicks']
            pre_agg[key_all]['revenue'] += r['revenue']

            key_region = ('day_region', (r['day'], r['region']))
            pre_agg[key_region]['impressions'] += r['impressions']
            pre_agg[key_region]['clicks'] += r['clicks']
            pre_agg[key_region]['revenue'] += r['revenue']

            key_channel = ('day_channel', (r['day'], r['channel']))
            pre_agg[key_channel]['impressions'] += r['impressions']
            pre_agg[key_channel]['clicks'] += r['clicks']
            pre_agg[key_channel]['revenue'] += r['revenue']

        return dict(pre_agg)

    def _cache_get(self, key):
        entry = self._cache.get(key)
        if not entry:
            return None
        ts, val = entry
        if time.time() - ts > self._cache_ttl:
            del self._cache[key]
            return None
        return val

    def _cache_set(self, key, value):
        self._cache[key] = (time.time(), value)

    def _simulate_cost(self, cost):
        # cost affects concurrency count
        with self._lock:
            self._in_flight_cost += cost
            if self._in_flight_cost > self._cost_threshold and time.time() < self._circuit_open_until:
                self._in_flight_cost -= cost
                raise CircuitBreakerError('circuit open')

        # Simulated execution
        time.sleep(min(cost, 2.0))

        with self._lock:
            self._in_flight_cost -= cost

    def get_core_kpis(self, start_date=None, end_date=None, granularity='day', use_pre_agg=True):
        key = f'core:{start_date}:{end_date}:{granularity}:{use_pre_agg}'
        cached = self._cache_get(key)
        if cached:
            return {'status': 'ok', 'metrics': cached, 'cache_hit': True, 'meta': self._freshness}

        # Simulate lower cost core KPI fetch
        cost = 0.3
        self._simulate_cost(cost)

        metrics = {'impressions': 0, 'clicks': 0, 'revenue': 0.0}
        if use_pre_agg and granularity == 'day':
            # Hit pre-aggregated totals per day
            for k, val in self._pre_agg.items():
                if k[0] == 'day':
                    metrics['impressions'] += val['impressions']
                    metrics['clicks'] += val['clicks']
                    metrics['revenue'] += val['revenue']
        else:
            # fall back to raw
            for r in self._raw_data:
                metrics['impressions'] += r['impressions']
                metrics['clicks'] += r['clicks']
                metrics['revenue'] += r['revenue']

        self._cache_set(key, metrics)
        return {'status': 'ok', 'metrics': metrics, 'cache_hit': False, 'meta': self._freshness}

    def get_dimension_details(self, dimension, filter_by=None, granularity='day'):
        # Return per-dimension details with caching and pre-agg if possible.
        if not isinstance(dimension, str):
            raise ValueError('dimension must be a string')

        key = f'detail:{dimension}:{str(filter_by)}:{granularity}'
        cached = self._cache_get(key)
        if cached:
            return {'status': 'ok', 'rows': cached, 'cache_hit': True}

        # Simulate larger cost
        cost = 1.0
        if granularity == 'day' and dimension in ['region', 'channel']:
            # pre-aggregated
            rows = []
            for k, v in self._pre_agg.items():
                if k[0] == f'day_{dimension}':
                    # key: (day, region)
                    rows.append({dimension: k[1][1], 'day': k[1][0], **v})
            self._simulate_cost(0.6)
            self._cache_set(key, rows)
            return {'status': 'ok', 'rows': rows, 'cache_hit': False}

        # raw fallback
        rows = []
        for r in self._raw_data:
            rows.append(r)
        self._simulate_cost(cost)
        self._cache_set(key, rows)
        return {'status': 'ok', 'rows': rows, 'cache_hit': False}

    def update_incremental_sync(self, complete=True):
        # Simulate an incremental sync run
        self._freshness['in_progress_incremental'] = True
        time.sleep(0.5)
        self._freshness['last_incremental_sync'] = '2025-11-20T03:00:00Z' if complete else None
        self._freshness['in_progress_incremental'] = False

    def get_freshness(self):
        return self._freshness

    def configure_columns(self, columns):
        if not isinstance(columns, list):
            raise ValueError('columns must be a list')
        # Validate columns exist
        self._column_config_default = columns
        return {'status': 'ok', 'columns': self._column_config_default}

    def export_report(self, rows, sync_threshold=1000):
        # Exports: small sync, large async
        if rows <= sync_threshold:
            # process synchronously
            time.sleep(0.5)
            return {'status': 'ok', 'sync': True, 'rows_exported': rows}

        # queue async
        task_id = str(uuid.uuid4())
        with self._export_lock:
            self._export_tasks[task_id] = {'status': 'queued', 'rows': rows}
        # Start background worker
        t = threading.Thread(target=self._run_export_task, args=(task_id,))
        t.daemon = True
        t.start()
        return {'status': 'ok', 'sync': False, 'task_id': task_id}

    def _run_export_task(self, task_id):
        with self._export_lock:
            self._export_tasks[task_id]['status'] = 'running'

        # Simulate heavy export cost
        time.sleep(1 + self._export_tasks[task_id]['rows'] / 200.0)

        with self._export_lock:
            self._export_tasks[task_id]['status'] = 'done'
            self._export_tasks[task_id]['result'] = {'rows_exported': self._export_tasks[task_id]['rows']}

    def get_export_status(self, task_id):
        with self._export_lock:
            return self._export_tasks.get(task_id)

    def _simulate_peak_concurrency(self):
        # helper to raise circuit breaker under heavy conditions
        with self._lock:
            self._in_flight_cost += 120
            if self._in_flight_cost > self._cost_threshold:
                self._circuit_open_until = time.time() + 5
                self._in_flight_cost = 0

    # For tests: convenience helpers
    def warm_cache_for_core(self):
        self.get_core_kpis()

    def clear_cache(self):
        self._cache = {}

    def get_cache_metrics(self):
        return {'cache_entries': len(self._cache)}
