import time
import json
from typing import Dict, Any

class BaselineReportService:
    """Baseline implementation: single heavy endpoint, no caching, synchronous exports."""

    def __init__(self):
        self.default_latency = 1.0  # seconds for baseline core

    def get_report(self, query: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        # simulate heavy processing: if granular dimension asked, add time
        latency = self.default_latency
        if query.get("dimensions"):
            latency += 1.5
        # simulate stale data in early morning
        if state.get("freshness_lag", 0) > 0:
            latency += 0.5
        time.sleep(latency)
        # Build result
        metrics = {"visits": 1000, "conversions": 50}
        response = {
            "status": "ok",
            "metrics": metrics,
            "latency": latency,
            "used_pre_agg": False,
            "cache_hit": False,
            "freshness": {
                "fresh": state.get("freshness_lag", 0) == 0,
                "lag_minutes": state.get("freshness_lag", 0),
            },
            "edge_case_flags": [],
        }

        # error handling for malformed input
        if "granularity" not in query:
            response["status"] = "error"
            response["errors"] = ["missing_granularity"]
        if not isinstance(query.get("dimensions", {}), (list, type(None))):
            response.setdefault("errors", []).append("invalid_dimensions_type")

        return response

    def export_report(self, query: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        latency = 2.0
        time.sleep(latency)
        return {"status": "exported", "format": "excel", "latency": latency}
