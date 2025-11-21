import os
import json
import time
from pathlib import Path
from src.service import BaselineReportService

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "test_scenarios.json"

def run_tests_and_collect(results_path):
    service = BaselineReportService()
    with open(SCENARIOS) as f:
        scenarios = json.load(f)

    results = []
    for s in scenarios:
        start = time.time()
        res = service.get_report(s["query"], s["state"])
        end = time.time()
        res_summary = {
            "id": s["id"],
            "status": res.get("status"),
            "latency": end - start,
            "cache_hit": res.get("cache_hit"),
            "used_pre_agg": res.get("used_pre_agg"),
            "freshness": res.get("freshness"),
            "errors": res.get("errors", []),
        }
        # validate expected
        expected = s.get("expected", {})
        passed = True
        if expected.get("status") and expected["status"] != res_summary["status"]:
            passed = False
        if expected.get("used_pre_agg") is True and res_summary.get("used_pre_agg"):
            passed = passed and True
        if expected.get("errors"):
            for e in expected["errors"]:
                if e not in res.get("errors", []):
                    passed = False
        res_summary["passed"] = passed
        results.append(res_summary)

    os.makedirs(results_path, exist_ok=True)
    out = Path(results_path) / "results_pre.json"
    with open(out, "w") as f:
        json.dump(results, f, indent=2)
    with open(Path(results_path)/"log_pre.txt","w") as f:
        f.write("\n".join([str(r) for r in results]))
    return results

if __name__ == "__main__":
    run_tests_and_collect(ROOT / "results")
