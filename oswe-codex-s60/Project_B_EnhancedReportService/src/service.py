"""
EnhancedReportService: optimized operational KPI reporting service with:
- Layered loading (core KPIs first, detailed dimensions later)
- Pre-aggregation simulation & caching
- Incremental freshness tracking
- Smart column configuration
- Concurrency control (cost-based throttling & circuit breaking)
- Asynchronous export queue
- Metric explanation metadata

Latency is simulated deterministically for testing; no real database connections.
"""
from __future__ import annotations

import hashlib
import json
import threading
import uuid
from typing import Any, Dict, List, Optional, Tuple

SUPPORTED_TIME_GRANULARITIES = {"day", "week", "month"}
SUPPORTED_DIMENSIONS = {"region", "channel", "campaign"}


class EnhancedReportService:
    def __init__(self, initial_state: Optional[Dict[str, Any]] = None):
        state = initial_state or {}
        self.peak_load: bool = state.get("peak_load", False)
        self.freshness_lag_minutes: int = state.get("freshness_lag_minutes", 0)
        self.incremental_in_progress: bool = state.get("incremental_in_progress", False)
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.cache_lock = threading.Lock()
        self.export_tasks: Dict[str, Dict[str, Any]] = {}
        self.export_lock = threading.Lock()
        # Pre-aggregated store is simulated; keyed by (time_granularity, dimension)
        self.pre_agg_store: Dict[str, Dict[str, Any]] = self._seed_pre_agg_store()
        self.metric_meta = {
            "total_revenue": "Total revenue across the selected period and filters.",
            "total_clicks": "Total clicks across the selected period and filters.",
            "conversion_rate": "Conversion rate = conversions / clicks.",
        }

    def _seed_pre_agg_store(self) -> Dict[str, Dict[str, Any]]:
        # Static simulated aggregates
        store = {}
        for tg in SUPPORTED_TIME_GRANULARITIES:
            for dim in SUPPORTED_DIMENSIONS:
                key = f"{tg}:{dim}"
                store[key] = {
                    "metrics": {
                        "total_revenue": 120000,
                        "total_clicks": 2500,
                        "conversion_rate": 0.048,
                    }
                }
        return store

    # ------------------ Validation ------------------
    def _validate_time_granularity(self, tg: Optional[str]) -> Tuple[bool, Optional[str]]:
        if not tg:
            return False, "time_granularity_required"
        if tg not in SUPPORTED_TIME_GRANULARITIES:
            return False, "invalid_time_granularity"
        return True, None

    def _validate_dimensions(self, dims: Any) -> Tuple[bool, Optional[str]]:
        if dims is None:
            return True, None
        if not isinstance(dims, list):
            return False, "dimensions_must_be_list"
        for d in dims:
            if not isinstance(d, str):
                return False, "dimension_not_string"
        return True, None

    # ------------------ Latency & Cost Simulation ------------------
    def _estimate_filter_cost(self, filters: Dict[str, Any]) -> int:
        if not filters:
            return 0
        def walk(obj, depth=1):
            if isinstance(obj, dict):
                return sum(walk(v, depth + 1) for v in obj.values()) + depth * 30
            if isinstance(obj, list):
                return sum(walk(v, depth + 1) for v in obj) + len(obj) * 20
            return 5
        return walk(filters)

    def _core_latency_ms(self, tg: Optional[str], filters: Dict[str, Any]) -> int:
        base = 300  # fast core from pre-agg
        if tg not in SUPPORTED_TIME_GRANULARITIES:
            base = 1800  # fallback raw
        return base + self._estimate_filter_cost(filters)

    def _dimension_latency_ms(self, tg: Optional[str], dims: List[str], filters: Dict[str, Any], cache_hit: bool, preagg_used: bool) -> int:
        if cache_hit:
            return 100
        if preagg_used:
            return 600 + self._estimate_filter_cost(filters)
        # raw
        return 2000 + self._estimate_filter_cost(filters)

    def _compute_cost(self, dims: List[str], filters: Dict[str, Any]) -> int:
        return len(dims) * 200 + self._estimate_filter_cost(filters)

    # ------------------ Freshness ------------------
    def _freshness_metadata(self) -> Dict[str, Any]:
        return {
            "last_full_sync": f"now_minus_{self.freshness_lag_minutes}m",
            "last_incremental_sync": None if self.incremental_in_progress else f"now_minus_{min(self.freshness_lag_minutes, 15)}m",
            "incremental_in_progress": self.incremental_in_progress,
            "incomplete_data": bool(self.incremental_in_progress or self.freshness_lag_minutes > 30),
        }

    # ------------------ Helpers ------------------
    def _hash_request(self, tg: Optional[str], dims: List[str], filters: Dict[str, Any]) -> str:
        return hashlib.md5(json.dumps({"t": tg, "d": dims, "f": filters}, sort_keys=True).encode()).hexdigest()

    def _apply_columns_config(self, metrics: Dict[str, Any], columns_config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if not columns_config:
            return metrics
        visible = columns_config.get("visible")
        order = columns_config.get("order")
        filtered = {k: v for k, v in metrics.items() if (visible is None or k in visible)}
        if order:
            ordered = {k: filtered[k] for k in order if k in filtered}
            # add any missing keys at the end
            for k, v in filtered.items():
                if k not in ordered:
                    ordered[k] = v
            return ordered
        return filtered

    # ------------------ Core KPI ------------------
    def get_core_kpis(self, time_granularity: Optional[str], filters: Optional[Dict[str, Any]] = None, columns_config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        filters = filters or {}
        ok_tg, err_tg = self._validate_time_granularity(time_granularity)
        ok_dims, err_dims = self._validate_dimensions([])
        errors = [e for e in [err_tg, err_dims] if e]
        if not ok_tg or not ok_dims:
            return {
                "status": "error",
                "metrics": [],
                "latency_ms": 0,
                "cache_hit": False,
                "pre_aggregation_used": False,
                "edge_case_flags": {"malformed_input": True},
                "errors": errors,
            }
        # pre-agg hit for supported tg
        preagg_used = True
        latency_ms = self._core_latency_ms(time_granularity, filters)
        metrics = {
            "total_revenue": 120000,
            "total_clicks": 2500,
            "conversion_rate": 0.048,
        }
        metrics = self._apply_columns_config(metrics, columns_config)
        return {
            "status": "success",
            "metrics": [metrics],
            "latency_ms": latency_ms,
            "cache_hit": False,
            "pre_aggregation_used": preagg_used,
            "edge_case_flags": {},
            "errors": [],
            "freshness": self._freshness_metadata(),
            "metric_meta": self.metric_meta,
        }

    # ------------------ Dimension / Slice ------------------
    def get_dimension_data(
        self,
        time_granularity: Optional[str],
        dimensions: Optional[List[str]] = None,
        filters: Optional[Dict[str, Any]] = None,
        columns_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        dims = dimensions or []
        filters = filters or {}

        ok_tg, err_tg = self._validate_time_granularity(time_granularity)
        ok_dims, err_dims = self._validate_dimensions(dims)
        errors = [e for e in [err_tg, err_dims] if e]
        if not ok_tg or not ok_dims:
            return {
                "status": "error",
                "metrics": [],
                "latency_ms": 0,
                "cache_hit": False,
                "pre_aggregation_used": False,
                "edge_case_flags": {"malformed_input": True},
                "errors": errors,
            }

        # Concurrency control / circuit breaker
        cost = self._compute_cost(dims, filters)
        throttle_threshold = 700 if self.peak_load else 9999
        if cost > throttle_threshold:
            return {
                "status": "throttled",
                "metrics": [],
                "latency_ms": 50,
                "cache_hit": False,
                "pre_aggregation_used": False,
                "edge_case_flags": {"circuit_breaker_triggered": True},
                "errors": ["query_cost_too_high"],
                "suggestion": "reduce_filters_or_dimensions",
            }

        key = self._hash_request(time_granularity, dims, filters)
        with self.cache_lock:
            cached = self.cache.get(key)
        cache_hit = cached is not None

        # Determine pre-agg availability
        preagg_used = False
        if not cache_hit:
            preagg_key = f"{time_granularity}:{dims[0]}" if dims else None
            if preagg_key and preagg_key in self.pre_agg_store and set(dims).issubset(SUPPORTED_DIMENSIONS):
                preagg_used = True
                base_metrics = self.pre_agg_store[preagg_key]["metrics"].copy()
            else:
                preagg_used = False
                base_metrics = {
                    "total_revenue": 110000,
                    "total_clicks": 2400,
                    "conversion_rate": 0.046,
                }
            # Localized slicing (simulate virtualization): filter application is light-weight
            metrics = self._apply_columns_config(base_metrics, columns_config)
            payload = [{"dimensions": dims, "filters": filters, "metrics": metrics}]
            with self.cache_lock:
                self.cache[key] = {"payload": payload, "pre_aggregation_used": preagg_used}
        else:
            payload = cached["payload"]
            preagg_used = cached.get("pre_aggregation_used", False)

        latency_ms = self._dimension_latency_ms(time_granularity, dims, filters, cache_hit, preagg_used)
        return {
            "status": "success",
            "metrics": payload,
            "latency_ms": latency_ms,
            "cache_hit": cache_hit,
            "pre_aggregation_used": preagg_used,
            "edge_case_flags": {},
            "errors": [],
            "freshness": self._freshness_metadata(),
            "metric_meta": self.metric_meta,
        }

    # ------------------ Export ------------------
    def start_export(self, dataset: List[Dict[str, Any]], export_params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        export_params = export_params or {}
        rows = export_params.get("rows", 1000)
        async_threshold = 2000
        task_id = str(uuid.uuid4())
        if rows <= async_threshold:
            # synchronous completion
            return {
                "export_status": "completed",
                "export_error": None,
                "export_rows": rows,
                "export_format": export_params.get("format", "csv"),
                "task_id": None,
            }
        # Async path
        task = {
            "status": "pending",
            "rows": rows,
            "format": export_params.get("format", "csv"),
            "result": None,
        }
        with self.export_lock:
            self.export_tasks[task_id] = task
        return {
            "export_status": "accepted",
            "task_id": task_id,
            "export_rows": rows,
            "export_format": task["format"],
        }

    def poll_export(self, task_id: str) -> Dict[str, Any]:
        with self.export_lock:
            task = self.export_tasks.get(task_id)
            if not task:
                return {"export_status": "not_found", "task_id": task_id}
            # Simulate immediate completion on first poll
            if task["status"] == "pending":
                task["status"] = "completed"
                task["result"] = {
                    "export_status": "completed",
                    "export_rows": task["rows"],
                    "export_format": task["format"],
                }
            return task["result"] or {"export_status": task["status"], "task_id": task_id}
