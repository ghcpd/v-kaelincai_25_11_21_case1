import time
import json

class BaselineReportService:
    """Monolithic baseline reporting service. No layered loading, no pre-aggregation,
    synchronous exports only, naive handling.
    """
    def __init__(self, backend_state=None):
        # backend_state: dict with keys cache_warm (bool), freshness_lag_minutes (int), peak_load (bool)
        self.state = backend_state or {"cache_warm": False, "freshness_lag_minutes": 0, "peak_load": False}

    def _simulate_raw_query(self, complexity=1):
        # complexity scales latency
        base_ms = 3000  # baseline heavy query ~3s
        penalty = 2000 if self.state.get("peak_load") else 0
        freshness_penalty = max(0, self.state.get("freshness_lag_minutes", 0) - 60) * 10
        latency_ms = base_ms * complexity + penalty + freshness_penalty
        # return latency ms (don't actually sleep for speed) but provide the value
        return latency_ms

    def request_full_report(self, query):
        """Return full page report (core + dimensions) synchronously."""
        # Validate
        if not isinstance(query, dict) or "time_granularity" not in query:
            return {"status":"error","errors":["missing time_granularity"],"metrics":{},"edge_case_flags":{}}

        complexity = 1
        if query.get("dimensions"):
            # nested filters increase complexity
            complexity += len(str(query.get("dimensions"))) // 50

        latency_ms = self._simulate_raw_query(complexity)

        # Build response
        result = {
            "status":"ok",
            "metrics":{
                "kpi_a": 1000 - self.state.get("freshness_lag_minutes",0),
                "kpi_b": 250,
            },
            "dimensions":{
                "region":[{"name":"North","value":600},{"name":"South","value":400}],
                "channel":[{"name":"Search","value":700},{"name":"Social","value":300}]
            },
            "latency_ms": latency_ms,
            "cache_hit": False,
            "pre_aggregated": False,
            "freshness": {"last_sync":"nightly_full","freshness_lag_minutes":self.state.get("freshness_lag_minutes",0)}
        }
        # Malformed inputs cause an error
        if not isinstance(query.get("dimensions"), (dict, type(None))):
            result.update({"status":"error","errors":["dimensions must be object or omitted"]})
        return result

    def export(self, query):
        """Synchronous-only export; large exports block and return large latency."""
        if not isinstance(query, dict) or "time_granularity" not in query:
            return {"status":"error","errors":["missing time_granularity"]}

        # size estimate
        size_rows = 1000
        if query.get("dimensions"):
            size_rows += 1000
        latency_ms = self._simulate_raw_query(complexity=int(1 + size_rows/1000))
        # Return simulated file content & latency
        return {"status":"ok","export_type":"sync","rows":size_rows,"latency_ms": latency_ms}
