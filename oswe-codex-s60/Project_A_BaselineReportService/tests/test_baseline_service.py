import json
import sys
from pathlib import Path
from typing import Any, Dict, List

# Ensure project src is importable when running directly
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.service import BaselineReportService

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS_PATH = ROOT.parent / "test_scenarios.json"
RESULTS_DIR = ROOT / "results"
LOGS_DIR = ROOT / "logs"
RESULTS_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)


def load_scenarios() -> List[Dict[str, Any]]:
    with open(SCENARIOS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def evaluate_checks(actual: Dict[str, Any], checks: Dict[str, Any]) -> List[str]:
    errors = []
    for key, expected in checks.items():
        if key == "status":
            if actual.get("status") != expected:
                errors.append(f"status mismatch: expected {expected}, got {actual.get('status')}")
        elif key == "latency_ms_gt":
            if not (actual.get("latency_ms", 0) > expected):
                errors.append(f"latency_ms_gt failed: expected > {expected}, got {actual.get('latency_ms')}")
        elif key == "latency_ms_lt":
            if not (actual.get("latency_ms", 0) < expected):
                errors.append(f"latency_ms_lt failed: expected < {expected}, got {actual.get('latency_ms')}")
        elif key == "cache_hit":
            if actual.get("cache_hit") != expected:
                errors.append(f"cache_hit mismatch: expected {expected}, got {actual.get('cache_hit')}")
        elif key == "pre_aggregation_used":
            if actual.get("pre_aggregation_used") != expected:
                errors.append(
                    f"pre_aggregation_used mismatch: expected {expected}, got {actual.get('pre_aggregation_used')}"
                )
        elif key == "edge_case_flag":
            flag = expected  # e.g., "malformed_input"
            actual_flags = actual.get("edge_case_flags", {})
            if not actual_flags.get(flag, False):
                errors.append(f"edge_case_flag {flag} expected True, got {actual_flags}")
        elif key == "export_status":
            if actual.get("export_status") != expected:
                errors.append(f"export_status mismatch: expected {expected}, got {actual.get('export_status')}")
        elif key == "export_error":
            if actual.get("export_error") != expected:
                errors.append(f"export_error mismatch: expected {expected}, got {actual.get('export_error')}")
        else:
            errors.append(f"unknown check key: {key}")
    return errors


def run_scenario(service: BaselineReportService, scenario: Dict[str, Any]) -> Dict[str, Any]:
    reqs = scenario.get("requests", [])
    primary_req = reqs[0] if reqs else {}
    core_params = primary_req.get("params", {})

    # Execute primary report call
    result = service.get_report(
        time_granularity=core_params.get("time_granularity"),
        dimensions=core_params.get("dimensions"),
        filters=core_params.get("filters"),
    )

    # Handle export if specified as separate request
    export_req = next((r for r in reqs if r.get("type") == "export"), None)
    if export_req:
        exp_params = export_req.get("params", {})
        export_params = exp_params.get("export_params")
        export_result = service.get_report(
            time_granularity=core_params.get("time_granularity"),
            dimensions=core_params.get("dimensions"),
            filters=core_params.get("filters"),
            export=True,
            export_params=export_params,
        )
        # Merge export fields into main result for evaluation
        for k in ["export_status", "export_error", "export_rows", "export_format"]:
            if k in export_result:
                result[k] = export_result[k]
    return result


def write_results(results: List[Dict[str, Any]], logfile: Path, results_file: Path) -> None:
    with open(results_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    with open(logfile, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")


def test_scenarios():
    service = BaselineReportService()
    scenarios = load_scenarios()
    results = []

    for scenario in scenarios:
        expected_pre = scenario.get("expected_pre", {})
        checks = expected_pre.get("checks", {})
        res = run_scenario(service, scenario)
        errors = evaluate_checks(res, checks)
        passed = len(errors) == 0
        results.append(
            {
                "scenario_id": scenario.get("id"),
                "passed": passed,
                "errors": errors,
                "actual": res,
                "expected_checks": checks,
            }
        )

    # Write outputs
    write_results(results, LOGS_DIR / "log_pre.txt", RESULTS_DIR / "results_pre.json")

    # Assert overall pass/fail
    failed = [r for r in results if not r["passed"]]
    assert not failed, f"Baseline scenarios failed: {[r['scenario_id'] for r in failed]}"


if __name__ == "__main__":
    test_scenarios()
