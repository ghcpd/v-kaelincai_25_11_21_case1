from __future__ import annotations

import json
import time
from collections import deque
from copy import deepcopy
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple


DATASET: List[Dict[str, Any]] = [
    {
        "date": "2025-11-19",
        "region": "NA",
        "channel": "search",
        "campaign": "retargeting",
        "impressions": 15000,
        "clicks": 320,
        "revenue": 1200,
    },
    {
        "date": "2025-11-19",
        "region": "EU",
        "channel": "display",
        "campaign": "brand",
        "impressions": 9000,
        "clicks": 210,
        "revenue": 900,
    },
    {
        "date": "2025-11-20",
        "region": "NA",
        "channel": "display",
        "campaign": "holiday",
        "impressions": 20000,
        "clicks": 400,
        "revenue": 1800,
    },
    {
        "date": "2025-11-20",
        "region": "APAC",
        "channel": "social",
        "campaign": "launch",
        "impressions": 12000,
        "clicks": 380,
        "revenue": 1600,
    },
    {
        "date": "2025-11-20",
        "region": "LATAM",
        "channel": "email",
        "campaign": "expansion",
        "impressions": 8000,
        "clicks": 140,
        "revenue": 700,
    },
    {
        "date": "2025-11-21",
        "region": "NA",
        "channel": "search",
        "campaign": "holiday",
        "impressions": 22000,
        "clicks": 460,
        "revenue": 2100,
    },
]

KPI_FIELDS = ("impressions", "clicks", "revenue")

METRIC_EXPLANATIONS = {
    "impressions": "Number of ad impressions served",
    "clicks": "Total clicks attributed to the request scope",
    "revenue": "Attributed revenue in USD",
}


def _parse_date(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d")


def _evaluate_filter(row: Dict[str, Any], condition: Dict[str, Any]) -> bool:
    if "all" in condition:
        return all(_evaluate_filter(row, clause) for clause in condition["all"])
    if "any" in condition:
        return any(_evaluate_filter(row, clause) for clause in condition["any"])
    if "not" in condition:
        return not _evaluate_filter(row, condition["not"])

    field = condition.get("field")
    op = condition.get("op", "eq")
    value = condition.get("value")
    if field not in row:
        return False
    candidate = row[field]
    if op == "eq":
        return candidate == value
    if op == "in":
        options = value if isinstance(value, list) else [value]
        return candidate in options
    if op == "contains":
        if not isinstance(candidate, str) or not isinstance(value, str):
            return False
        return value.lower() in candidate.lower()
    return False


def _apply_filters(rows: List[Dict[str, Any]], filters: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not filters:
        return rows
    return [row for row in rows if _evaluate_filter(row, filters)]


def _aggregate_rows(rows: List[Dict[str, Any]], dimensions: List[str]) -> Dict[str, Any]:
    totals = {field: 0 for field in KPI_FIELDS}
    for row in rows:
        for field in KPI_FIELDS:
            totals[field] += row.get(field, 0)

    breakdown: Dict[str, Dict[str, float]] = {}
    if dimensions:
        for row in rows:
            key = "|".join(str(row.get(dim, "n/a")) for dim in dimensions)
            bucket = breakdown.setdefault(key, {field: 0 for field in KPI_FIELDS})
            for field in KPI_FIELDS:
                bucket[field] += row.get(field, 0)
    return {"totals": totals, "breakdown": breakdown}


def _collect_filter_fields(filter_spec: Dict[str, Any], bucket: Optional[set] = None) -> set:
    bucket = bucket or set()
    if "all" in filter_spec or "any" in filter_spec:
        for clause in filter_spec.get("all") or filter_spec.get("any") or []:
            _collect_filter_fields(clause, bucket)
        return bucket
    if "not" in filter_spec:
        _collect_filter_fields(filter_spec["not"], bucket)
        return bucket
    field = filter_spec.get("field")
    if field:
        bucket.add(field)
    return bucket


class LayeredCache:
    def __init__(self) -> None:
        self.core_cache: Dict[str, Dict[str, Any]] = {}
        self.dimension_cache: Dict[str, Dict[str, Any]] = {}

    def get(self, layer: str, key: str) -> Optional[Dict[str, Any]]:
        cache = self.core_cache if layer == "core" else self.dimension_cache
        return cache.get(key)

    def set(self, layer: str, key: str, value: Dict[str, Any]) -> None:
        cache = self.core_cache if layer == "core" else self.dimension_cache
        cache[key] = value


class PreAggregator:
    """Simulates a ClickHouse/Druid pre-aggregation table."""

    def __init__(self, rows: List[Dict[str, Any]]) -> None:
        table: Dict[Tuple[str, str, str], Dict[str, float]] = {}
        for row in rows:
            key = (row["date"], row["region"], row["channel"])
            bucket = table.setdefault(key, {field: 0 for field in KPI_FIELDS})
            for field in KPI_FIELDS:
                bucket[field] += row.get(field, 0)
        self.daily_region_channel = table

    def query(self, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        granularity = request.get("time_granularity")
        dims = request.get("dimensions", [])
        filters = request.get("filters")
        if granularity != "daily":
            return None
        if any(dim not in {"region", "channel"} for dim in dims):
            return None
        if filters:
            referenced = _collect_filter_fields(filters)
            invalid = referenced - {"region", "channel"}
            if invalid:
                return None

        time_range = request.get("time_range", {})
        start = _parse_date(time_range["start"])
        end = _parse_date(time_range["end"])
        rows: List[Dict[str, Any]] = []
        for (date_value, region, channel), metrics in self.daily_region_channel.items():
            date_obj = _parse_date(date_value)
            if start <= date_obj <= end:
                rows.append(
                    {
                        "date": date_value,
                        "region": region,
                        "channel": channel,
                        **metrics,
                    }
                )
        if filters:
            rows = _apply_filters(rows, filters)
        return _aggregate_rows(rows, dims)


class FreshnessTracker:
    def __init__(self, state: Dict[str, Any]) -> None:
        now = datetime.utcnow()
        self.last_full_sync = self._coerce_datetime(
            state.get("last_full_sync")
        ) or (now.replace(hour=1, minute=0, second=0, microsecond=0))
        lag_minutes = state.get("freshness_lag_minutes", 0)
        self.last_incremental_sync = self._coerce_datetime(
            state.get("last_incremental_sync")
        ) or (now - timedelta(minutes=lag_minutes))
        self.incremental_incomplete = bool(state.get("incremental_incomplete"))
        self.early_morning = bool(state.get("early_morning"))

    def snapshot(self) -> Dict[str, Any]:
        status = "complete"
        in_progress = False
        if self.incremental_incomplete or self.early_morning:
            status = "in_progress"
            in_progress = True
        elif datetime.utcnow() - self.last_incremental_sync > timedelta(hours=6):
            status = "lagging"
        freshness = {
            "status": status,
            "last_full_sync": self.last_full_sync.isoformat(),
            "last_incremental_sync": self.last_incremental_sync.isoformat(),
            "in_progress": in_progress,
        }
        if in_progress:
            freshness["eta_minutes"] = 45
        return freshness

    @staticmethod
    def _coerce_datetime(value: Any) -> Optional[datetime]:
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value)
            except ValueError:
                return None
        return None


class ConcurrencyController:
    def __init__(self, threshold: float = 120.0) -> None:
        self.threshold = threshold
        self.recent_costs: deque[float] = deque(maxlen=6)
        self.circuit_open_until: Optional[float] = None

    def evaluate(self, request: Dict[str, Any], context: Dict[str, Any]) -> Tuple[bool, bool, str]:
        now = time.time()
        if self.circuit_open_until and now < self.circuit_open_until:
            return False, True, "circuit_breaker_open"

        cost = self._estimate_cost(request)
        peak = context.get("peak_load") or False
        effective_threshold = self.threshold * (0.7 if peak else 1.0)
        self.recent_costs.append(cost)
        if cost > effective_threshold:
            if peak:
                self.circuit_open_until = now + 4
                return False, True, "cost_exceeded_during_peak"
            return False, False, "cost_exceeded"
        if len(self.recent_costs) == self.recent_costs.maxlen:
            avg_cost = sum(self.recent_costs) / len(self.recent_costs)
            if avg_cost > self.threshold * 1.1:
                self.circuit_open_until = now + 4
                return False, True, "rolling_window_overload"
        return True, False, ""

    def _estimate_cost(self, request: Dict[str, Any]) -> float:
        base = 40.0
        base += len(request.get("dimensions", [])) * 12.0
        filters = request.get("filters")
        if filters:
            base += len(_collect_filter_fields(filters)) * 15.0
        export = request.get("export")
        if export:
            base += export.get("requested_columns", 0) * 5.0
            base += export.get("estimated_rows", 0) / 200.0
        if request.get("layer") == "dimension":
            base *= 1.2
        return base


class ExportQueue:
    def __init__(self) -> None:
        self.tasks: Dict[str, Dict[str, Any]] = {}
        self.sequence = 0

    def submit(self, export_payload: Dict[str, Any], size_hint: int) -> Dict[str, Any]:
        if size_hint <= 2500:
            return {
                "mode": "sync",
                "payload": export_payload,
                "ready": True,
                "task_id": None,
            }
        self.sequence += 1
        task_id = f"export-{self.sequence}"
        self.tasks[task_id] = {
            "status": "pending",
            "payload": export_payload,
            "size": size_hint,
            "created_at": time.time(),
        }
        return {"mode": "async", "ready": False, "task_id": task_id}

    def poll(self, task_id: str) -> Dict[str, Any]:
        task = self.tasks.get(task_id)
        if not task:
            return {"status": "error", "message": "unknown task"}
        if task["status"] == "pending" and time.time() - task["created_at"] > 0.25:
            task["status"] = "complete"
            task["result"] = {
                "rows": task["size"],
                "generated_at": datetime.utcnow().isoformat(),
            }
        return {"status": task["status"], **{k: v for k, v in task.items() if k != "status"}}


class EnhancedReportService:
    def __init__(self, initial_state: Optional[Dict[str, Any]] = None) -> None:
        self.initial_state = initial_state or {}
        self.cache = LayeredCache()
        self.pre_aggregator = PreAggregator(DATASET)
        self.freshness = FreshnessTracker(self.initial_state)
        self.concurrency_guard = ConcurrencyController()
        self.export_queue = ExportQueue()
        self.core_initialized = bool(self.initial_state.get("cache_pre_warm"))
        self.local_dataset = DATASET[:]

    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        request = deepcopy(request)
        layer = request.get("layer", "core")
        step_name = request.get("step_name", layer)

        if layer == "export" and request.get("action") == "poll":
            return self._poll_export(request, step_name)

        validation_errors = self._validate_request(request)
        if validation_errors:
            return self._build_response(
                status="bad_request",
                latency_ms=50,
                metrics={},
                errors=validation_errors,
                metadata={"layer": layer, "cache_hit": False, "pre_aggregation_used": False},
                edge_case_flags=["validation_failure"],
                step_name=step_name,
            )

        context = {**self.initial_state}
        context.update(request.get("context", {}))
        allowed, circuit_open, reason = self.concurrency_guard.evaluate(request, context)
        if not allowed:
            status = "circuit_open" if circuit_open else "rate_limited"
            edge_flags = ["circuit_breaker"] if circuit_open else ["throttled"]
            return self._build_response(
                status=status,
                latency_ms=35,
                metrics={},
                errors=[reason],
                metadata={"layer": layer, "cache_hit": False, "pre_aggregation_used": False, "circuit_breaker": circuit_open},
                edge_case_flags=edge_flags,
                step_name=step_name,
            )

        if layer == "core":
            response = self._handle_core(request, step_name)
            self.core_initialized = True
            return response
        if layer == "dimension":
            return self._handle_dimension(request, step_name)
        if layer == "export":
            return self._handle_export(request, step_name)

        return self._build_response(
            status="bad_request",
            latency_ms=40,
            metrics={},
            errors=[f"Unknown layer {layer}"],
            metadata={"layer": layer},
            edge_case_flags=["invalid_layer"],
            step_name=step_name,
        )

    def _poll_export(self, request: Dict[str, Any], step_name: str) -> Dict[str, Any]:
        task_id = request.get("task_id")
        if not task_id:
            return self._build_response(
                status="bad_request",
                latency_ms=10,
                metrics={},
                errors=["task_id required for polling"],
                metadata={"layer": "export"},
                edge_case_flags=["missing_task_id"],
                step_name=step_name,
            )
        task_state = self.export_queue.poll(task_id)
        edge_flags = ["async_export"]
        return {
            "status": task_state["status"],
            "latency_ms": 20,
            "metrics": {},
            "metadata": {
                "layer": "export",
                "task_id": task_id,
                "cache_hit": True,
                "pre_aggregation_used": False,
            },
            "errors": [] if task_state["status"] != "error" else [task_state.get("message", "poll failed")],
            "edge_case_flags": edge_flags,
            "step": step_name,
            "export": task_state.get("result"),
        }

    def _handle_core(self, request: Dict[str, Any], step_name: str) -> Dict[str, Any]:
        cache_key = self._cache_key(request)
        cached = self.cache.get("core", cache_key)
        cache_hit = cached is not None
        pre_aggregation_used = False
        if cache_hit:
            metrics = cached["metrics"]
            pre_aggregation_used = cached["pre_aggregation_used"]
        else:
            metrics, pre_aggregation_used = self._run_core_query(request)
            self.cache.set("core", cache_key, {"metrics": metrics, "pre_aggregation_used": pre_aggregation_used})
        latency_ms = self._latency_profile("core", cache_hit, pre_aggregation_used)

        freshness = self.freshness.snapshot()
        edge_flags: List[str] = []
        if freshness.get("in_progress"):
            edge_flags.append("incremental_in_progress")

        metadata = {
            "layer": "core",
            "cache_hit": cache_hit,
            "pre_aggregation_used": pre_aggregation_used,
            "freshness": freshness,
            "columns": request.get("columns") or [],
            "metric_explanations": METRIC_EXPLANATIONS,
            "circuit_breaker": False,
        }

        return self._build_response(
            status="ok",
            latency_ms=latency_ms,
            metrics=metrics,
            errors=[],
            metadata=metadata,
            edge_case_flags=edge_flags,
            step_name=step_name,
        )

    def _handle_dimension(self, request: Dict[str, Any], step_name: str) -> Dict[str, Any]:
        cache_key = self._cache_key(request)
        cached = self.cache.get("dimension", cache_key)
        cache_hit = cached is not None
        virtualization_info: Dict[str, Any] = {}
        if cache_hit:
            metrics = cached["metrics"]
        else:
            rows = self._filter_rows(request)
            virtual_window = request.get("virtual_window", {"offset": 0, "limit": 50})
            offset = max(0, virtual_window.get("offset", 0))
            limit = max(1, virtual_window.get("limit", 50))
            virtualization_info = {"offset": offset, "limit": limit}
            window_rows = rows[offset : offset + limit]
            metrics = _aggregate_rows(window_rows, request.get("dimensions", []))
            metrics["window_count"] = len(window_rows)
            self.cache.set("dimension", cache_key, {"metrics": metrics})
        latency_ms = self._latency_profile("dimension", cache_hit, False)
        metadata = {
            "layer": "dimension",
            "cache_hit": cache_hit,
            "pre_aggregation_used": False,
            "virtualization": virtualization_info or {"offset": 0, "limit": len(metrics.get("breakdown", {}))},
            "columns": request.get("columns") or [],
            "metric_explanations": METRIC_EXPLANATIONS,
        }
        edge_flags = ["localized_slice"]
        if cache_hit:
            edge_flags.append("cache_hit")
        if not self.core_initialized:
            edge_flags.append("dimension_before_core")

        return self._build_response(
            status="ok",
            latency_ms=latency_ms,
            metrics=metrics,
            errors=[],
            metadata=metadata,
            edge_case_flags=edge_flags,
            step_name=step_name,
        )

    def _handle_export(self, request: Dict[str, Any], step_name: str) -> Dict[str, Any]:
        export_options = request.get("export") or {}
        columns = export_options.get("columns") or list(KPI_FIELDS)
        size_hint = export_options.get("row_estimate", 0)
        payload = {
            "columns": columns,
            "filters": request.get("filters"),
            "generated_at": datetime.utcnow().isoformat(),
        }
        submission = self.export_queue.submit(payload, size_hint)
        metadata = {
            "layer": "export",
            "cache_hit": False,
            "pre_aggregation_used": False,
            "columns": columns,
            "task_id": submission.get("task_id"),
        }
        edge_flags = []
        if submission["mode"] == "async":
            edge_flags.append("async_export")
        latency_ms = 80 if submission["mode"] == "sync" else 35
        return self._build_response(
            status="accepted",
            latency_ms=latency_ms,
            metrics={},
            errors=[],
            metadata=metadata,
            edge_case_flags=edge_flags,
            step_name=step_name,
            export={
                "mode": submission["mode"],
                "task_id": submission.get("task_id"),
                "ready": submission["ready"],
            },
        )

    def _run_core_query(self, request: Dict[str, Any]) -> Tuple[Dict[str, Any], bool]:
        aggregated = self.pre_aggregator.query(request)
        if aggregated:
            return aggregated, True
        rows = self._filter_rows(request)
        return _aggregate_rows(rows, request.get("dimensions", [])), False

    def _filter_rows(self, request: Dict[str, Any]) -> List[Dict[str, Any]]:
        time_range = request.get("time_range", {})
        start = _parse_date(time_range["start"])
        end = _parse_date(time_range["end"])
        rows = [
            row
            for row in self.local_dataset
            if start <= _parse_date(row["date"]) <= end
        ]
        return _apply_filters(rows, request.get("filters"))

    def _latency_profile(self, layer: str, cache_hit: bool, pre_aggregation_used: bool) -> float:
        base = 950.0 if layer == "core" else 420.0
        if cache_hit:
            base *= 0.45
        if pre_aggregation_used:
            base *= 0.65
        if self.initial_state.get("peak_load"):
            base *= 1.2
        return max(55.0, base)

    def _cache_key(self, request: Dict[str, Any]) -> str:
        important = {
            "time_granularity": request.get("time_granularity"),
            "time_range": request.get("time_range"),
            "dimensions": request.get("dimensions"),
            "filters": request.get("filters"),
            "columns": request.get("columns"),
            "layer": request.get("layer"),
        }
        return json.dumps(important, sort_keys=True)

    def _validate_request(self, request: Dict[str, Any]) -> List[str]:
        if request.get("layer") == "export" and request.get("action") == "poll":
            return []
        errors: List[str] = []
        time_range = request.get("time_range")
        if not time_range:
            errors.append("time_range is required")
        else:
            try:
                start = _parse_date(time_range["start"])
                end = _parse_date(time_range["end"])
                if start > end:
                    errors.append("invalid time_range: start after end")
            except Exception:
                errors.append("time_range must use YYYY-MM-DD format")
        granularity = request.get("time_granularity")
        if granularity not in {"daily", "weekly", "monthly"}:
            errors.append("time_granularity missing or invalid")
        dimensions = request.get("dimensions", [])
        if not isinstance(dimensions, list):
            errors.append("dimensions must be a list")
        else:
            for dim in dimensions:
                if not isinstance(dim, str):
                    errors.append("dimension entries must be strings")
        filters = request.get("filters")
        if filters and not isinstance(filters, dict):
            errors.append("filters must be dict when provided")
        return errors

    def _build_response(
        self,
        *,
        status: str,
        latency_ms: float,
        metrics: Dict[str, Any],
        errors: List[str],
        metadata: Dict[str, Any],
        edge_case_flags: List[str],
        step_name: str,
        export: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        response = {
            "status": status,
            "latency_ms": latency_ms,
            "metrics": metrics,
            "errors": errors,
            "metadata": metadata,
            "edge_case_flags": edge_case_flags,
            "step": step_name,
            "metadata": {
                **metadata,
                "metric_explanations": metadata.get("metric_explanations", METRIC_EXPLANATIONS),
            },
        }
        if export is not None:
            response["export"] = export
        return response


__all__ = ["EnhancedReportService"]
