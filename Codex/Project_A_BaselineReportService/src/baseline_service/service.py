from __future__ import annotations

import time
from copy import deepcopy
from datetime import datetime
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
        allowed = value if isinstance(value, list) else [value]
        return candidate in allowed
    if op == "contains":
        if not isinstance(candidate, str) or not isinstance(value, str):
            return False
        return value.lower() in candidate.lower()
    return False


def _apply_filters(rows: List[Dict[str, Any]], filters: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not filters:
        return rows
    return [row for row in rows if _evaluate_filter(row, filters)]


def _build_dimension_key(row: Dict[str, Any], dimensions: List[str]) -> Tuple:
    return tuple(row.get(dim) for dim in dimensions)


def _aggregate_rows(rows: List[Dict[str, Any]], dimensions: List[str]) -> Dict[str, Any]:
    totals = {field: 0 for field in KPI_FIELDS}
    for row in rows:
        for field in KPI_FIELDS:
            totals[field] += row.get(field, 0)

    breakdown: Dict[str, Dict[str, float]] = {}
    if dimensions:
        for row in rows:
            key = _build_dimension_key(row, dimensions)
            key_name = "|".join(str(part) for part in key)
            bucket = breakdown.setdefault(key_name, {field: 0 for field in KPI_FIELDS})
            for field in KPI_FIELDS:
                bucket[field] += row.get(field, 0)
    return {"totals": totals, "breakdown": breakdown}


class BaselineReportService:
    """Monolithic reference implementation without performance optimizations."""

    def __init__(self, initial_state: Optional[Dict[str, Any]] = None) -> None:
        self.initial_state = initial_state or {}
        self.request_history: List[Dict[str, Any]] = []

    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        request = deepcopy(request)
        step_name = request.get("step_name", request.get("layer", "full"))
        start = time.perf_counter()
        validation_errors = self._validate_request(request)
        if validation_errors:
            latency_ms = self._simulate_latency(request, duration_override=1200)
            return self._response(
                status="error",
                latency_ms=latency_ms,
                metrics={},
                errors=validation_errors,
                metadata={"layer": step_name, "cache_hit": False},
                edge_case_flags=["invalid_payload"],
                step_name=step_name,
            )

        filtered_rows = self._run_query(request)
        metrics = _aggregate_rows(filtered_rows, request.get("dimensions", []))
        latency_ms = self._simulate_latency(request)
        status = "ok"
        edge_flags: List[str] = ["full_reload_per_slice"]
        if self.initial_state.get("peak_load") and latency_ms > 4500:
            status = "timeout"
            edge_flags.append("peak_timeout")

        metadata = {
            "layer": step_name,
            "cache_hit": False,
            "pre_aggregation_used": False,
            "freshness": {
                "status": "unknown",
                "last_sync": self.initial_state.get("last_sync", "untracked"),
            },
            "export_mode": "sync",
            "columns": request.get("columns") or [],
            "metric_explanations": {},
        }

        response = self._response(
            status=status,
            latency_ms=latency_ms,
            metrics=metrics,
            errors=[],
            metadata=metadata,
            edge_case_flags=edge_flags,
            step_name=step_name,
        )

        export_options = request.get("export")
        if export_options:
            response["export"] = self._handle_export(export_options, metrics, latency_ms)

        self.request_history.append(
            {"request": request, "response_status": response["status"], "latency_ms": latency_ms}
        )
        return response

    def _run_query(self, request: Dict[str, Any]) -> List[Dict[str, Any]]:
        time_range = request.get("time_range", {})
        start_date = _parse_date(time_range["start"])
        end_date = _parse_date(time_range["end"])
        rows_in_range = [
            row
            for row in DATASET
            if start_date <= _parse_date(row["date"]) <= end_date
        ]
        filters = request.get("filters")
        return _apply_filters(rows_in_range, filters)

    def _handle_export(
        self, export_options: Dict[str, Any], metrics: Dict[str, Any], latency_ms: float
    ) -> Dict[str, Any]:
        filename = export_options.get("filename", "report.xlsx")
        return {
            "mode": "sync",
            "filename": filename,
            "columns": export_options.get("columns") or list(KPI_FIELDS),
            "row_count": len(metrics.get("breakdown", {})) or 1,
            "estimated_ms": latency_ms + 500,
        }

    def _simulate_latency(self, request: Dict[str, Any], duration_override: Optional[float] = None) -> float:
        if duration_override is not None:
            return duration_override
        base = 4200.0
        base += len(request.get("dimensions", [])) * 180
        filters = request.get("filters")
        if filters:
            base += self._estimate_filter_cost(filters) * 45
        if request.get("layer") == "dimension":
            base += 320
        if self.initial_state.get("peak_load"):
            base += 380
        return base

    def _estimate_filter_cost(self, filters: Dict[str, Any]) -> int:
        if "all" in filters or "any" in filters:
            buckets = filters.get("all") or filters.get("any") or []
            return sum(self._estimate_filter_cost(bucket) for bucket in buckets) + 1
        if "not" in filters:
            return 1 + self._estimate_filter_cost(filters["not"])
        return 1

    def _validate_request(self, request: Dict[str, Any]) -> List[str]:
        errors: List[str] = []
        time_range = request.get("time_range")
        if not time_range or "start" not in time_range or "end" not in time_range:
            errors.append("time_range.start and time_range.end are required")
        else:
            try:
                start_date = _parse_date(time_range["start"])
                end_date = _parse_date(time_range["end"])
                if start_date > end_date:
                    errors.append("time_range start must be before end")
            except ValueError:
                errors.append("time_range must use YYYY-MM-DD format")

        granularity = request.get("time_granularity")
        if granularity not in {"daily", "weekly", "monthly"}:
            errors.append("time_granularity must be daily/weekly/monthly")

        dimensions = request.get("dimensions", [])
        if dimensions and not isinstance(dimensions, list):
            errors.append("dimensions must be a list")
        else:
            for dim in dimensions:
                if not isinstance(dim, str):
                    errors.append("dimensions entries must be strings")

        return errors

    def _response(
        self,
        *,
        status: str,
        latency_ms: float,
        metrics: Dict[str, Any],
        errors: List[str],
        metadata: Dict[str, Any],
        edge_case_flags: List[str],
        step_name: str,
    ) -> Dict[str, Any]:
        return {
            "status": status,
            "latency_ms": latency_ms,
            "metrics": metrics,
            "metadata": metadata,
            "errors": errors,
            "edge_case_flags": edge_case_flags,
            "step": step_name,
        }


__all__ = ["BaselineReportService"]
