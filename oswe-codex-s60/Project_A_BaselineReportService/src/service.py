"""
BaselineReportService: a monolithic, heavy-weight operational KPI report service.
- Single endpoint `get_report` performing full data fetch and aggregation.
- No layered loading, no pre-aggregation, no caching, no freshness metadata.
- Synchronous export only.

This module also provides simple validation and latency simulation utilities.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional, Tuple


SUPPORTED_TIME_GRANULARITIES = {"day", "week", "month"}


class BaselineReportService:
    def __init__(self):
        # No caching/pre-aggregation in baseline
        pass

    def _simulate_latency_ms(self, time_granularity: str, dimensions: List[str], filters: Dict[str, Any]) -> int:
        """Simulate heavy latency (~4.2s P95) with additional cost per dimension/filter complexity."""
        base = 4200  # ms, baseline P95
        dim_cost = len(dimensions) * 200
        filter_cost = self._estimate_filter_cost(filters)
        return base + dim_cost + filter_cost

    def _estimate_filter_cost(self, filters: Dict[str, Any]) -> int:
        if not filters:
            return 0
        # Rough complexity: nested structures and list sizes contribute to cost
        def walk(obj, depth=1):
            if isinstance(obj, dict):
                return sum(walk(v, depth + 1) for v in obj.values()) + depth * 50
            if isinstance(obj, list):
                return sum(walk(v, depth + 1) for v in obj) + len(obj) * 30
            return 10
        return walk(filters)

    def _validate_request(self, time_granularity: Optional[str], dimensions: Any) -> Tuple[bool, List[str]]:
        errors = []
        if not time_granularity:
            errors.append("time_granularity_required")
        elif time_granularity not in SUPPORTED_TIME_GRANULARITIES:
            errors.append("invalid_time_granularity")
        if dimensions is None:
            # allow None => empty list
            dimensions = []
        elif not isinstance(dimensions, list):
            errors.append("dimensions_must_be_list")
        else:
            # Ensure all dimensions are strings
            for d in dimensions:
                if not isinstance(d, str):
                    errors.append("dimension_not_string")
                    break
        return len(errors) == 0, errors

    def _generate_kpi_payload(self, time_granularity: str, dimensions: List[str], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        # Baseline returns a single aggregated row.
        # Data is static/simulated for testing purposes.
        return [
            {
                "time_granularity": time_granularity,
                "dimensions": dimensions,
                "filters": filters,
                "metrics": {
                    "total_revenue": 100000,
                    "total_clicks": 2000,
                    "conversion_rate": 0.05,
                },
            }
        ]

    def _hash_request(self, time_granularity: str, dimensions: List[str], filters: Dict[str, Any]) -> str:
        return hashlib.md5(json.dumps({"t": time_granularity, "d": dimensions, "f": filters}, sort_keys=True).encode()).hexdigest()

    def get_report(
        self,
        time_granularity: Optional[str],
        dimensions: Optional[List[str]] = None,
        filters: Optional[Dict[str, Any]] = None,
        export: bool = False,
        export_params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Execute a heavyweight KPI report query. No caching/pre-aggregation.
        Returns a dict with status, metrics, latency_ms, cache_hit (always False), pre_aggregation_used (False), edge_case_flags, errors.
        If export=True, performs a synchronous export.
        """
        dimensions = dimensions or []
        filters = filters or {}

        ok, errors = self._validate_request(time_granularity, dimensions)
        if not ok:
            return {
                "status": "error",
                "metrics": [],
                "latency_ms": 0,
                "cache_hit": False,
                "pre_aggregation_used": False,
                "edge_case_flags": {"malformed_input": True},
                "errors": errors,
            }

        latency_ms = self._simulate_latency_ms(time_granularity, dimensions, filters)
        metrics_payload = self._generate_kpi_payload(time_granularity, dimensions, filters)

        response = {
            "status": "success",
            "metrics": metrics_payload,
            "latency_ms": latency_ms,
            "cache_hit": False,
            "pre_aggregation_used": False,
            "edge_case_flags": {},
            "errors": [],
            "freshness": None,
        }

        if export:
            export_result = self._perform_synchronous_export(metrics_payload, export_params or {})
            response.update(export_result)

        return response

    def _perform_synchronous_export(self, metrics_payload: List[Dict[str, Any]], export_params: Dict[str, Any]) -> Dict[str, Any]:
        # Baseline only supports synchronous exports; large exports may fail.
        requested_rows = export_params.get("rows", 1000)
        max_rows = 5000  # arbitrary limit for baseline synchronous export
        if requested_rows > max_rows:
            return {
                "export_status": "failed",
                "export_error": "export_too_large",
                "export_rows": requested_rows,
            }
        # Simulate CSV export content size without writing files
        return {
            "export_status": "completed",
            "export_error": None,
            "export_rows": requested_rows,
            "export_format": export_params.get("format", "csv"),
        }
