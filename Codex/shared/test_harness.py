from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple


REPO_ROOT = Path(__file__).resolve().parents[1]
SCENARIO_FILE = REPO_ROOT / "test_scenarios.json"


def _import_services() -> Tuple[type, type]:
    sys.path.insert(0, str(REPO_ROOT / "Project_A_BaselineReportService" / "src"))
    sys.path.insert(0, str(REPO_ROOT / "Project_B_EnhancedReportService" / "src"))
    from baseline_service.service import BaselineReportService  # type: ignore
    from enhanced_service.service import EnhancedReportService  # type: ignore

    return BaselineReportService, EnhancedReportService


def _load_scenarios() -> List[Dict[str, Any]]:
    with SCENARIO_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _resolve_task_reference(step_request: Dict[str, Any], prior_steps: Dict[str, Dict[str, Any]]) -> None:
    task_from = step_request.pop("task_id_from", None)
    if not task_from:
        return
    source = prior_steps.get(task_from)
    if not source:
        return
    task_id = None
    export_payload = source.get("export") or {}
    if isinstance(export_payload, dict):
        task_id = export_payload.get("task_id")
    if not task_id:
        task_id = source.get("metadata", {}).get("task_id")
    if task_id:
        step_request["task_id"] = task_id


def _check_membership(container: List[str], expected: List[str]) -> Tuple[bool, List[str]]:
    missing = [item for item in expected if item not in container]
    return (len(missing) == 0, missing)


def _evaluate_step(response: Dict[str, Any], expectation: Dict[str, Any]) -> Tuple[bool, List[str]]:
    if not expectation:
        return True, []
    issues: List[str] = []
    if "status" in expectation and response.get("status") != expectation["status"]:
        issues.append(f"status expected {expectation['status']} got {response.get('status')}")
    if "max_latency_ms" in expectation and response.get("latency_ms", 0) > expectation["max_latency_ms"]:
        issues.append(
            f"latency {response.get('latency_ms')} exceeds {expectation['max_latency_ms']} (step {response.get('step')})"
        )
    metadata = response.get("metadata", {})
    if "cache_hit" in expectation and metadata.get("cache_hit") != expectation["cache_hit"]:
        issues.append(f"cache_hit expected {expectation['cache_hit']} got {metadata.get('cache_hit')}")
    if "pre_aggregation" in expectation and metadata.get("pre_aggregation_used") != expectation["pre_aggregation"]:
        issues.append(
            f"pre_aggregation expected {expectation['pre_aggregation']} got {metadata.get('pre_aggregation_used')}"
        )
    if "freshness_status" in expectation:
        freshness = metadata.get("freshness", {})
        if freshness.get("status") != expectation["freshness_status"]:
            issues.append(f"freshness status expected {expectation['freshness_status']} got {freshness.get('status')}")
        if expectation.get("in_progress") is not None:
            if bool(freshness.get("in_progress")) != bool(expectation["in_progress"]):
                issues.append("freshness in_progress flag mismatch")
    if expectation.get("export_mode"):
        export = response.get("export") or {}
        if export.get("mode") != expectation["export_mode"]:
            issues.append(f"export mode expected {expectation['export_mode']} got {export.get('mode')}")
    if expectation.get("circuit_breaker") is not None:
        if metadata.get("circuit_breaker") != expectation["circuit_breaker"]:
            issues.append("circuit breaker flag mismatch")
    if "required_edge_flags" in expectation:
        ok, missing = _check_membership(response.get("edge_case_flags", []), expectation["required_edge_flags"])
        if not ok:
            issues.append(f"missing edge flags: {missing}")
    if "error_contains" in expectation and expectation["error_contains"]:
        found = any(expectation["error_contains"] in err for err in response.get("errors", []))
        if not found:
            issues.append(f"expected error containing {expectation['error_contains']}")
    if expectation.get("async_task"):
        export = response.get("export") or {}
        if export.get("mode") != "async":
            issues.append("expected async export task")
    if expectation.get("expect_errors") is not None:
        has_errors = bool(response.get("errors"))
        if has_errors != expectation["expect_errors"]:
            issues.append("error presence mismatch")
    return len(issues) == 0, issues


def _apply_summary_expectations(response_flags: List[str], expectation: Dict[str, Any], errors: List[str]) -> None:
    if expectation.get("edge_case_flags"):
        ok, missing = _check_membership(response_flags, expectation["edge_case_flags"])
        if not ok:
            errors.append(f"scenario missing edge flags: {missing}")
    if expectation.get("errors"):
        ok, missing = _check_membership(response_flags, expectation["errors"])
        if not ok:
            errors.append(f"expected scenario errors not surfaced: {missing}")


def _execute_variant(
    label_key: str,
    service_cls: type,
    scenarios: List[Dict[str, Any]],
) -> Dict[str, Any]:
    results = []
    total_latency = 0.0
    total_steps = 0
    cache_hits = 0
    pre_agg_hits = 0
    pass_count = 0
    fail_count = 0
    scenarios_with_edge = 0

    for scenario in scenarios:
        service = service_cls(initial_state=scenario.get("initial_state"))
        steps_output: List[Dict[str, Any]] = []
        previous_steps: Dict[str, Dict[str, Any]] = {}
        scenario_pass = True
        scenario_errors: List[str] = []
        expectation = scenario[label_key]
        for step in scenario.get("steps", []):
            request = json.loads(json.dumps(step["request"]))
            request["step_name"] = step["name"]
            _resolve_task_reference(request, previous_steps)
            wait_ms = step.get("wait_ms", 0)
            if wait_ms:
                time.sleep(wait_ms / 1000.0)
            response = service.handle_request(request)
            previous_steps[step["name"]] = response
            steps_output.append(response)
            total_latency += response.get("latency_ms", 0)
            total_steps += 1
            if response.get("metadata", {}).get("cache_hit"):
                cache_hits += 1
            if response.get("metadata", {}).get("pre_aggregation_used"):
                pre_agg_hits += 1
            expected_step = expectation.get("steps", {}).get(step["name"], {})
            passed, issues = _evaluate_step(response, expected_step)
            if not passed:
                scenario_pass = False
                scenario_errors.extend(issues)
        summary_expectation = expectation.get("summary", {})
        response_flags = sorted({flag for step_out in steps_output for flag in step_out.get("edge_case_flags", [])})
        if summary_expectation:
            _apply_summary_expectations(response_flags, summary_expectation, scenario_errors)

        if scenario_errors:
            scenario_pass = False
        if scenario_pass:
            pass_count += 1
        else:
            fail_count += 1
        if response_flags:
            scenarios_with_edge += 1

        results.append(
            {
                "scenario_id": scenario["id"],
                "description": scenario["description"],
                "status": "passed" if scenario_pass else "failed",
                "steps": [
                    {
                        "name": step["name"],
                        "status": output.get("status"),
                        "latency_ms": output.get("latency_ms"),
                        "cache_hit": output.get("metadata", {}).get("cache_hit"),
                        "pre_aggregation_used": output.get("metadata", {}).get("pre_aggregation_used"),
                        "edge_case_flags": output.get("edge_case_flags", []),
                        "errors": output.get("errors", []),
                    }
                    for step, output in zip(scenario.get("steps", []), steps_output)
                ],
                "issues": scenario_errors,
                "edge_case_flags": response_flags,
            }
        )

    average_latency = total_latency / total_steps if total_steps else 0.0
    cache_hit_rate = cache_hits / total_steps if total_steps else 0.0
    pre_agg_rate = pre_agg_hits / total_steps if total_steps else 0.0
    edge_case_ratio = scenarios_with_edge / len(scenarios) if scenarios else 0.0
    return {
        "summary": {
            "total_scenarios": len(scenarios),
            "steps_executed": total_steps,
            "passed": pass_count,
            "failed": fail_count,
            "average_latency_ms": round(average_latency, 2),
            "cache_hit_rate": round(cache_hit_rate, 3),
            "pre_aggregation_rate": round(pre_agg_rate, 3),
            "edge_case_coverage_ratio": round(edge_case_ratio, 3),
        },
        "scenarios": results,
    }


def _compare(pre: Dict[str, Any], post: Dict[str, Any]) -> Dict[str, Any]:
    pre_summary = pre["summary"]
    post_summary = post["summary"]
    ratios = {
        "latency_reduction_ratio": 0.0,
        "cache_hit_improvement": 0.0,
        "error_delta": 0,
        "edge_case_coverage_gain": 0.0,
    }
    pre_latency = pre_summary.get("average_latency_ms") or 1
    post_latency = post_summary.get("average_latency_ms") or 1
    ratios["latency_reduction_ratio"] = round(pre_latency / post_latency, 3)
    ratios["cache_hit_improvement"] = round(
        post_summary.get("cache_hit_rate", 0) - pre_summary.get("cache_hit_rate", 0), 3
    )
    ratios["error_delta"] = pre_summary.get("failed", 0) - post_summary.get("failed", 0)
    ratios["edge_case_coverage_gain"] = round(
        post_summary.get("edge_case_coverage_ratio", 0) - pre_summary.get("edge_case_coverage_ratio", 0), 3
    )
    return ratios


def _write_output(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _write_log(path: Path, label: str, results: Dict[str, Any]) -> None:
    lines = [f"Test results for {label}", "-" * 60]
    summary = results["summary"]
    lines.append(f"Scenarios: {summary['total_scenarios']}  Passed: {summary['passed']}  Failed: {summary['failed']}")
    lines.append(
        f"Average latency: {summary['average_latency_ms']} ms | Cache hit rate: {summary['cache_hit_rate']}"
    )
    for scenario in results["scenarios"]:
        prefix = "[PASS]" if scenario["status"] == "passed" else "[FAIL]"
        lines.append(f"{prefix} {scenario['scenario_id']}: {scenario['description']}")
        if scenario["issues"]:
            for issue in scenario["issues"]:
                lines.append(f"  - {issue}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def run_test_harness(project_label: str, results_dir: Path, logs_dir: Path) -> bool:
    Baseline, Enhanced = _import_services()
    scenarios = _load_scenarios()
    pre_results = _execute_variant("expected_pre", Baseline, scenarios)
    post_results = _execute_variant("expected_post", Enhanced, scenarios)
    comparison = _compare(pre_results, post_results)
    pre_results["summary"]["comparison_to_post"] = comparison
    post_results["summary"]["comparison_to_pre"] = comparison

    _write_output(results_dir / "results_pre.json", pre_results)
    _write_output(results_dir / "results_post.json", post_results)
    _write_log(logs_dir / "log_pre.txt", f"{project_label} (baseline)", pre_results)
    _write_log(logs_dir / "log_post.txt", f"{project_label} (enhanced)", post_results)

    return pre_results["summary"]["failed"] == 0 and post_results["summary"]["failed"] == 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Scenario driven regression harness")
    parser.add_argument("--project-label", required=True, help="Name of the project invoking the harness")
    parser.add_argument("--results-dir", required=True, help="Directory for json outputs")
    parser.add_argument("--logs-dir", required=True, help="Directory for log outputs")
    args = parser.parse_args()
    results_dir = Path(args.results_dir)
    logs_dir = Path(args.logs_dir)

    success = run_test_harness(args.project_label, results_dir=results_dir, logs_dir=logs_dir)
    if not success:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
