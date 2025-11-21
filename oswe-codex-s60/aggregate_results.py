import json
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent
SCENARIOS_PATH = ROOT / "test_scenarios.json"
PRE_PATH = ROOT / "Project_A_BaselineReportService" / "results" / "results_pre.json"
POST_PATH = ROOT / "Project_B_EnhancedReportService" / "results" / "results_post.json"
OUTPUT_RESULTS_DIR = ROOT / "results"
OUTPUT_RESULTS_DIR.mkdir(exist_ok=True)


def load_json(path: Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def summarize():
    scenarios = load_json(SCENARIOS_PATH)
    pre = load_json(PRE_PATH)
    post = load_json(POST_PATH)

    scenario_map = {s["id"]: s for s in scenarios}
    pre_map = {r["scenario_id"]: r for r in pre}
    post_map = {r["scenario_id"]: r for r in post}

    num_scenarios = len(scenarios)
    pre_passed = sum(1 for r in pre if r.get("passed"))
    post_passed = sum(1 for r in post if r.get("passed"))

    # Edge-case coverage: scenarios whose id contains keywords or expected checks signal edge cases
    edge_case_ids = [s["id"] for s in scenarios if any(k in s["id"] for k in ["malformed", "complex", "peak", "early_morning", "export"])]
    edge_case_covered = sum(1 for sid in edge_case_ids if sid in post_map)
    edge_case_ratio = edge_case_covered / max(1, len(edge_case_ids))

    # Latency improvement for scenarios where both have latency info
    improvements = []
    for sid in scenario_map:
        pre_res = pre_map.get(sid, {})
        post_res = post_map.get(sid, {})
        pre_lat = pre_res.get("actual", {}).get("latency_ms")
        post_aux = post_res.get("aux", {})
        post_lat = None
        if post_aux.get("latency_core_ms"):
            post_lat = post_aux.get("latency_core_ms")
        elif post_aux.get("latency_dim_ms"):
            post_lat = post_aux.get("latency_dim_ms")
        if isinstance(pre_lat, (int, float)) and isinstance(post_lat, (int, float)):
            improvements.append((sid, pre_lat, post_lat))

    avg_improvement_ratio = None
    if improvements:
        ratios = [pre_lat / post_lat for _, pre_lat, post_lat in improvements if post_lat]
        if ratios:
            avg_improvement_ratio = sum(ratios) / len(ratios)

    # Cache hit rate simulation (from enhanced results)
    cache_hits = 0
    cache_total = 0
    for r in post:
        aux = r.get("aux", {})
        if "cache_hit_second" in aux:
            cache_total += 1
            cache_hits += 1 if aux.get("cache_hit_second") else 0
    cache_hit_rate = cache_hits / cache_total if cache_total else None

    # Freshness behavior
    freshness_notes = []
    if "early_morning_freshness" in post_map:
        fres = post_map["early_morning_freshness"].get("actual", {}).get("freshness", {})
        freshness_notes.append(f"Enhanced freshness incomplete_data={fres.get('incomplete_data')}")

    # Concurrency behavior differences
    concurrency_notes = []
    if "peak_load_concurrency_control" in pre_map and "peak_load_concurrency_control" in post_map:
        concurrency_notes.append(
            f"Pre status={pre_map['peak_load_concurrency_control']['actual'].get('status')}, Post status={post_map['peak_load_concurrency_control']['actual'].get('status')}"
        )

    # Export behavior differences
    export_notes = []
    if "export_behavior_async" in pre_map and "export_behavior_async" in post_map:
        export_notes.append(
            f"Pre export_status={pre_map['export_behavior_async']['actual'].get('export_status')}, Post export_status={post_map['export_behavior_async']['aux'].get('export_status')}"
        )

    summary = {
        "num_scenarios": num_scenarios,
        "pre_passed": pre_passed,
        "post_passed": post_passed,
        "edge_case_ratio": edge_case_ratio,
        "avg_improvement_ratio": avg_improvement_ratio,
        "cache_hit_rate": cache_hit_rate,
        "freshness_notes": freshness_notes,
        "concurrency_notes": concurrency_notes,
        "export_notes": export_notes,
    }

    with open(OUTPUT_RESULTS_DIR / "aggregate_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Generate compare_report.md
    md_lines = [
        "# Compare Report\n",
        f"- Scenarios: {num_scenarios}\n",
        f"- Baseline passed: {pre_passed}\n",
        f"- Enhanced passed: {post_passed}\n",
        f"- Edge-case coverage ratio: {edge_case_ratio:.2f}\n",
    ]
    if avg_improvement_ratio:
        md_lines.append(f"- Avg latency improvement ratio (pre/post): {avg_improvement_ratio:.2f}\n")
    if cache_hit_rate is not None:
        md_lines.append(f"- Cache hit rate (enhanced): {cache_hit_rate:.2f}\n")
    if freshness_notes:
        md_lines.append("- Freshness: " + "; ".join(freshness_notes) + "\n")
    if concurrency_notes:
        md_lines.append("- Concurrency: " + "; ".join(concurrency_notes) + "\n")
    if export_notes:
        md_lines.append("- Export: " + "; ".join(export_notes) + "\n")

    md_lines.append("\n## Pass/Fail Matrix\n")
    md_lines.append("Scenario | Baseline | Enhanced\n")
    md_lines.append("--- | --- | ---\n")
    for s in scenarios:
        sid = s["id"]
        pre_ok = pre_map.get(sid, {}).get("passed")
        post_ok = post_map.get(sid, {}).get("passed")
        md_lines.append(f"{sid} | {pre_ok} | {post_ok}\n")

    with open(ROOT / "compare_report.md", "w", encoding="utf-8") as f:
        f.writelines(md_lines)


if __name__ == "__main__":
    summarize()
