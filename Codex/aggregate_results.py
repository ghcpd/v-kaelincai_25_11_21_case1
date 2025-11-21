from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Dict, List


ROOT = Path(__file__).resolve().parent
PROJECT_A = ROOT / "Project_A_BaselineReportService"
PROJECT_B = ROOT / "Project_B_EnhancedReportService"


def load_results() -> Dict[str, Dict]:
    baseline_file = PROJECT_A / "results" / "results_pre.json"
    enhanced_file = PROJECT_B / "results" / "results_post.json"
    baseline = json.loads(baseline_file.read_text(encoding="utf-8"))
    enhanced = json.loads(enhanced_file.read_text(encoding="utf-8"))
    return {"baseline": baseline, "enhanced": enhanced}


def build_matrix(baseline: Dict, enhanced: Dict) -> str:
    base_map = {entry["scenario_id"]: entry for entry in baseline["scenarios"]}
    enhanced_map = {entry["scenario_id"]: entry for entry in enhanced["scenarios"]}
    scenario_ids = [entry["scenario_id"] for entry in baseline["scenarios"]]
    lines = ["| Scenario | Baseline | Enhanced | Notes |", "| --- | --- | --- | --- |"]
    for scenario_id in scenario_ids:
        base_entry = base_map[scenario_id]
        enhanced_entry = enhanced_map.get(scenario_id, {})
        base_status = base_entry.get("status", "n/a")
        enhanced_status = enhanced_entry.get("status", "n/a")
        note = []
        if base_status != enhanced_status:
            note.append(f"Delta: {base_status} → {enhanced_status}")
        if enhanced_entry.get("edge_case_flags"):
            note.append(f"Enhanced flags: {', '.join(enhanced_entry['edge_case_flags'])}")
        elif base_entry.get("edge_case_flags"):
            note.append(f"Baseline flags: {', '.join(base_entry['edge_case_flags'])}")
        lines.append(f"| {scenario_id} | {base_status} | {enhanced_status} | {'; '.join(note) or '—'} |")
    return "\n".join(lines)


def summarize_metrics(baseline: Dict, enhanced: Dict) -> Dict[str, float]:
    b_summary = baseline["summary"]
    e_summary = enhanced["summary"]
    return {
        "baseline_latency": b_summary["average_latency_ms"],
        "enhanced_latency": e_summary["average_latency_ms"],
        "latency_reduction_ratio": b_summary["comparison_to_post"]["latency_reduction_ratio"],
        "baseline_cache_hit_rate": b_summary["cache_hit_rate"],
        "enhanced_cache_hit_rate": e_summary["cache_hit_rate"],
        "cache_hit_gain": b_summary["comparison_to_post"]["cache_hit_improvement"],
        "edge_case_gain": b_summary["comparison_to_post"]["edge_case_coverage_gain"],
        "error_delta": b_summary["comparison_to_post"]["error_delta"],
    }


def describe_section(title: str, bullets: List[str]) -> str:
    joined = "\n".join(f"- {item}" for item in bullets)
    return f"## {title}\n{joined}\n"


def build_report(baseline: Dict, enhanced: Dict) -> str:
    metrics = summarize_metrics(baseline, enhanced)
    matrix_block = build_matrix(baseline, enhanced)

    latency_notes = [
        f"Baseline average latency: {metrics['baseline_latency']} ms",
        f"Enhanced average latency: {metrics['enhanced_latency']} ms",
        f"Latency reduction ratio: {metrics['latency_reduction_ratio']}x faster",
    ]

    edge_notes = [
        f"Baseline edge-case coverage: {baseline['summary']['edge_case_coverage_ratio']}",
        f"Enhanced edge-case coverage: {enhanced['summary']['edge_case_coverage_ratio']}",
        f"Coverage gain: {metrics['edge_case_gain']}",
    ]

    concurrency_notes = [
        "Scenario peak_load_costly_dimension: baseline timed out, enhanced triggered circuit breaker.",
        "Cost-based throttling now prevents tail latency spikes during peak windows.",
    ]

    freshness_notes = [
        "Early-morning scenario exposes freshness metadata and incremental progress indicators.",
        "Baseline provided no freshness hints and risked stale reads.",
    ]

    export_notes = [
        "Large exports automatically switch to async queue with polling hook.",
        "Baseline blocked entire request thread and lacked task tracking; poll attempt returned error.",
    ]

    summary_notes = [
        f"Cache hit rate improvement: {metrics['cache_hit_gain']}",
        f"Error delta (positive favors enhanced): {metrics['error_delta']}",
        "Metric explanations now bundled with every response for UI tooltips.",
    ]

    sections = [
        "# compare_report",
        "## Pass/Fail Matrix",
        matrix_block,
        describe_section("Latency Comparison", latency_notes),
        describe_section("Edge-Case Handling", edge_notes),
        describe_section("Concurrency Behavior", concurrency_notes),
        describe_section("Freshness Handling", freshness_notes),
        describe_section("Export Behavior", export_notes),
        describe_section("Overall Summary", summary_notes),
    ]
    return "\n".join(sections)


def copy_results() -> None:
    dest_dir = ROOT / "results"
    dest_dir.mkdir(exist_ok=True)
    shutil.copyfile(PROJECT_A / "logs" / "log_pre.txt", dest_dir / "log_pre_baseline.txt")
    shutil.copyfile(PROJECT_B / "logs" / "log_post.txt", dest_dir / "log_post_enhanced.txt")
    shutil.copyfile(PROJECT_A / "results" / "results_pre.json", dest_dir / "baseline_results.json")
    shutil.copyfile(PROJECT_B / "results" / "results_post.json", dest_dir / "enhanced_results.json")


def main() -> None:
    payload = load_results()
    report = build_report(payload["baseline"], payload["enhanced"])
    copy_results()
    (ROOT / "compare_report.md").write_text(report, encoding="utf-8")


if __name__ == "__main__":
    main()
