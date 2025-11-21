import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.service import EnhancedReportService

SCENARIOS_PATH = ROOT.parent / "test_scenarios.json"
RESULTS_DIR = ROOT / "results"
LOGS_DIR = ROOT / "logs"
RESULTS_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)


def load_scenarios() -> List[Dict[str, Any]]:
    with open(SCENARIOS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def evaluate_checks(actual: Dict[str, Any], checks: Dict[str, Any], aux: Dict[str, Any]) -> List[str]:
    errors = []
    for key, expected in checks.items():
        if key == "status":
            if actual.get("status") != expected:
                errors.append(f"status mismatch: expected {expected}, got {actual.get('status')}")
        elif key == "latency_core_ms_lt":
            if not (aux.get("latency_core_ms", 0) < expected):
                errors.append(f"latency_core_ms_lt failed: expected < {expected}, got {aux.get('latency_core_ms')}")
        elif key == "latency_dim_ms_lt":
            if not (aux.get("latency_dim_ms", 0) < expected):
                errors.append(f"latency_dim_ms_lt failed: expected < {expected}, got {aux.get('latency_dim_ms')}")
        elif key == "cache_hit_on_second_dim_call":
            if aux.get("cache_hit_second", False) != expected:
                errors.append(f"cache_hit_on_second_dim_call mismatch: expected {expected}, got {aux.get('cache_hit_second')}")
        elif key == "pre_aggregation_used":
            if not actual.get("pre_aggregation_used") == expected:
                errors.append(f"pre_aggregation_used mismatch: expected {expected}, got {actual.get('pre_aggregation_used')}")
        elif key == "freshness_incomplete_data":
            freshness = actual.get("freshness", {})
            if freshness.get("incomplete_data") != expected:
                errors.append(f"freshness_incomplete_data mismatch: expected {expected}, got {freshness.get('incomplete_data')}")
        elif key == "circuit_breaker_triggered":
            flags = actual.get("edge_case_flags", {})
            if flags.get("circuit_breaker_triggered") != expected:
                errors.append(f"circuit_breaker_triggered mismatch: expected {expected}, got {flags}")
        elif key == "export_async":
            if aux.get("export_async") != expected:
                errors.append(f"export_async mismatch: expected {expected}, got {aux.get('export_async')}")
        elif key == "export_status":
            if aux.get("export_status") != expected:
                errors.append(f"export_status mismatch: expected {expected}, got {aux.get('export_status')}")
        elif key == "malformed_input":
            if actual.get("status") != "error":
                errors.append(f"malformed_input expected error status, got {actual.get('status')}")
        else:
            errors.append(f"unknown check key: {key}")
    return errors


def run_scenario(service: EnhancedReportService, scenario: Dict[str, Any]) -> Dict[str, Any]:
    # Layered loading when applicable; scenario requests define types
    reqs = scenario.get("requests", [])
    aux = {}
    last_response = None
    # Core request first if provided
    core_req = next((r for r in reqs if r.get("type") == "core_kpis"), None)
    dim_req = next((r for r in reqs if r.get("type") == "dimension_details"), None)

    if core_req:
        params = core_req.get("params", {})
        core_resp = service.get_core_kpis(
            time_granularity=params.get("time_granularity"),
            filters=params.get("filters"),
            columns_config=params.get("columns_config"),
        )
        aux["latency_core_ms"] = core_resp.get("latency_ms")
        last_response = core_resp

    if dim_req:
        params = dim_req.get("params", {})
        dim_resp1 = service.get_dimension_data(
            time_granularity=params.get("time_granularity"),
            dimensions=params.get("dimensions"),
            filters=params.get("filters"),
            columns_config=params.get("columns_config"),
        )
        aux["latency_dim_ms"] = dim_resp1.get("latency_ms")
        last_response = dim_resp1
        # Second call to test cache behavior (when applicable)
        dim_resp2 = service.get_dimension_data(
            time_granularity=params.get("time_granularity"),
            dimensions=params.get("dimensions"),
            filters=params.get("filters"),
            columns_config=params.get("columns_config"),
        )
        aux["cache_hit_second"] = dim_resp2.get("cache_hit")
        last_response = dim_resp2

    # Export if specified
    export_req = next((r for r in reqs if r.get("type") == "export"), None)
    if export_req:
        params = export_req.get("params", {})
        # use last_response metrics as dataset if available
        metrics_obj = last_response.get("metrics") if last_response else []
        dataset = metrics_obj if isinstance(metrics_obj, list) else []
        export_resp = service.start_export(dataset, params.get("export_params"))
        if export_resp.get("task_id"):
            aux["export_async"] = True
            poll_resp = service.poll_export(export_resp["task_id"])
            aux["export_status"] = poll_resp.get("export_status")
        else:
            aux["export_async"] = False
            aux["export_status"] = export_resp.get("export_status")
        aux["export_response"] = export_resp

    return {"response": last_response or {}, "aux": aux}


def write_results(results: List[Dict[str, Any]], logfile: Path, results_file: Path) -> None:
    with open(results_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    with open(logfile, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")


def test_scenarios():
    scenarios = load_scenarios()
    results = []

    for scenario in scenarios:
        init_state = scenario.get("initial_state", {})
        service = EnhancedReportService(initial_state=init_state)
        expected_post = scenario.get("expected_post", {})
        checks = expected_post.get("checks", {})

        run_res = run_scenario(service, scenario)
        actual = run_res["response"]
        aux = run_res["aux"]
        errors = evaluate_checks(actual, checks, aux)
        passed = len(errors) == 0

        results.append(
            {
                "scenario_id": scenario.get("id"),
                "passed": passed,
                "errors": errors,
                "actual": actual,
                "aux": aux,
                "expected_checks": checks,
            }
        )

    write_results(results, LOGS_DIR / "log_post.txt", RESULTS_DIR / "results_post.json")

    failed = [r for r in results if not r["passed"]]
    assert not failed, f"Enhanced scenarios failed: {[r['scenario_id'] for r in failed]}"


if __name__ == "__main__":
    test_scenarios()
