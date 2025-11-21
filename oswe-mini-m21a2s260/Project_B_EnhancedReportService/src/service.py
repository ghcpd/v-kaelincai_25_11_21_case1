import time
import json
import threading
import queue
from typing import Dict, Any, List

class CircuitBreaker:
    def __init__(self, failure_threshold=3):
        self.failures = 0
        self.failure_threshold = failure_threshold

    def record_failure(self):
        self.failures += 1

    def should_open(self):
        return self.failures >= self.failure_threshold

class EnhancedReportService:
    def __init__(self):
        # simulated caches and pre-aggregates
        self.core_cache = {}
        self.detail_cache = {}
        self.pre_agg = set(["day", "channel", "region"])
        self.lock = threading.Lock()
        self.circuit = CircuitBreaker()

        # export queue
        self.export_queue = queue.Queue()
        t = threading.Thread(target=self._export_worker, daemon=True)
        t.start()

    def _export_worker(self):
        while True:
            task = self.export_queue.get()
            time.sleep(1.0)  # simulate export time
            task["result"] = {"status": "exported_async", "task_id": task["id"]}
            self.export_queue.task_done()

    def get_core_kpis(self, query: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        # normalize filters to a stable, hashable representation
        filters_json = json.dumps(query.get("filters") or {}, sort_keys=True)
        key = (query.get("date"), filters_json)
        # fast path for cached core KPI
        if key in self.core_cache:
            return {"metrics": self.core_cache[key], "cache_hit": True, "latency": 0.05}
        # simulate quick aggregation
        time.sleep(0.1)
        metrics = {"visits": 1200, "conversions": 60}
        self.core_cache[key] = metrics
        return {"metrics": metrics, "cache_hit": False, "latency": 0.1}

    def get_details(self, query: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        # check circuit when peak
        if state.get("peak_load") and query.get("cost", 1) > 5:
            self.circuit.record_failure()
            if self.circuit.should_open():
                return {"status": "fallback", "reason": "circuit_open", "edge_case_flags": ["rate_limited"]}

        # pre-aggregation decision
        pre = query.get("granularity") in self.pre_agg

        # simulate layered detail fetch with caching
        key = (query.get("granularity"), tuple(query.get("dimensions" or [])))
        if key in self.detail_cache:
            return {"status": "ok", "data": self.detail_cache[key], "used_pre_agg": pre, "cache_hit": True, "latency": 0.05}

        time.sleep(0.5 if pre else 1.5)
        data = [{"region": "north", "visits": 600}, {"region": "south", "visits": 600}]
        self.detail_cache[key] = data
        return {"status": "ok", "data": data, "used_pre_agg": pre, "cache_hit": False, "latency": 0.5 if pre else 1.5}

    def get_report(self, query: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        # layered: return core then expect details
        core = self.get_core_kpis(query, state)
        res = {"status": "ok", "core": core, "freshness": {"fresh": state.get("freshness_lag", 0) == 0, "lag_minutes": state.get("freshness_lag", 0)}}

        # include explanation metadata
        res["meta"] = {"explanations": {"visits": "unique visitor count", "conversions": "actions"}}

        # do not fetch details by default unless asked
        if query.get("dimensions"):
            details = self.get_details(query, state)
            res["details"] = details

        # validate inputs
        if "granularity" not in query:
            res["status"] = "error"
            res["errors"] = ["missing_granularity"]
        if not isinstance(query.get("dimensions", []), list):
            res.setdefault("errors", []).append("invalid_dimensions_type")

        return res

    def export_report(self, query: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        size_estimate = query.get("size", 10)
        if size_estimate > 100:
            # enqueue async
            task = {"id": time.time(), "query": query, "state": state, "result": None}
            self.export_queue.put(task)
            return {"status": "queued", "task_id": task["id"]}
        else:
            time.sleep(0.2)
            return {"status": "exported", "format": "excel"}
