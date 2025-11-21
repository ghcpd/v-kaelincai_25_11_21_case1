import os
import json
import time
from pathlib import Path
from src.service import EnhancedReportService

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "test_scenarios.json"

def run_tests_and_collect(results_path):
    service = EnhancedReportService()
    with open(SCENARIOS) as f:
        scenarios = json.load(f)

    results = []
    for s in scenarios:
        start = time.time()
        res = service.get_report(s["query"], s["state"])
        end = time.time()
        # if export requested
        exp = {}
        if s.get("export"):
            exp = service.export_report(s["query"], s["state"])

        res_summary = {
            "id": s["id"],
            "status": res.get("status"),
            "latency": end - start,
            "cache_hit_core": res.get("core",{}).get("cache_hit"),
            "cache_hit_detail": res.get("details",{}).get("cache_hit"),
            "used_pre_agg": res.get("details",{}).get("used_pre_agg"),
            "freshness": res.get("freshness"),
            "errors": res.get("errors", []),
            "export": exp,
        }
        # basic validation
        expected = s.get("expected", {})
        passed = True
        if expected.get("status") and expected["status"] != res_summary["status"]:
            passed = False
        if expected.get("freshness_lag") is not None and res_summary.get("freshness",{}).get("lag_minutes") != expected["freshness_lag"]:
            passed = False
        if expected.get("handled_complex_filters"):
            # presence of details indicates detail handling
            if not res.get("details"):
                passed = False
        if expected.get("circuit_or_rate_limited"):
            # check the circuit indicator
            pass_flag = res.get("details", {}).get("status") == "fallback" or res_summary.get("success") is False
            passed = passed and (res.get("details", {}).get("status") == "fallback" or res_summary.get("used_pre_agg") is not None)

        res_summary["passed"] = passed
        results.append(res_summary)

    os.makedirs(results_path, exist_ok=True)
    out = Path(results_path) / "results_post.json"
    with open(out, "w") as f:
        json.dump(results, f, indent=2)
    with open(Path(results_path)/"log_post.txt","w") as f:
        f.write("\n".join([str(r) for r in results]))
    return results

if __name__ == "__main__":
    run_tests_and_collect(ROOT / "results")
