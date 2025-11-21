"""
Generate comparison report between baseline and enhanced implementations
"""
import json
import os
from pathlib import Path
from typing import Dict, Any


class ComparisonReportGenerator:
    def __init__(self):
        self.baseline_results = None
        self.enhanced_results = None
        
    def load_results(self):
        """Load test results from both projects"""
        results_dir = Path("results")
        
        baseline_path = results_dir / "results_pre.json"
        enhanced_path = results_dir / "results_post.json"
        
        if baseline_path.exists():
            with open(baseline_path, 'r') as f:
                self.baseline_results = json.load(f)
        else:
            print(f"Warning: Baseline results not found at {baseline_path}")
            
        if enhanced_path.exists():
            with open(enhanced_path, 'r') as f:
                self.enhanced_results = json.load(f)
        else:
            print(f"Warning: Enhanced results not found at {enhanced_path}")
    
    def calculate_improvements(self) -> Dict[str, Any]:
        """Calculate improvement metrics"""
        if not self.baseline_results or not self.enhanced_results:
            return {}
        
        baseline_summary = self.baseline_results.get("summary", {})
        enhanced_summary = self.enhanced_results.get("summary", {})
        
        # Pass rate improvement
        baseline_pass_rate = baseline_summary.get("pass_rate", 0)
        enhanced_pass_rate = enhanced_summary.get("pass_rate", 0)
        pass_rate_delta = enhanced_pass_rate - baseline_pass_rate
        
        # Latency improvement
        baseline_avg_time = baseline_summary.get("avg_time", 0)
        enhanced_avg_time = enhanced_summary.get("avg_time", 0)
        latency_reduction = ((baseline_avg_time - enhanced_avg_time) / baseline_avg_time * 100) if baseline_avg_time > 0 else 0
        
        # Enhancement features
        enhancements = enhanced_summary.get("enhancements", {})
        
        return {
            "pass_rate_delta": pass_rate_delta,
            "latency_reduction_percent": latency_reduction,
            "baseline_avg_latency": baseline_avg_time,
            "enhanced_avg_latency": enhanced_avg_time,
            "enhancements": enhancements
        }
    
    def generate_markdown_report(self) -> str:
        """Generate markdown comparison report"""
        report_lines = []
        
        report_lines.append("# Operational Report Enhancement - Comparison Report")
        report_lines.append("")
        report_lines.append(f"**Generated:** {self.enhanced_results.get('timestamp', 'N/A') if self.enhanced_results else 'N/A'}")
        report_lines.append("")
        report_lines.append("---")
        report_lines.append("")
        
        # Executive Summary
        report_lines.append("## Executive Summary")
        report_lines.append("")
        
        improvements = self.calculate_improvements()
        
        if improvements:
            report_lines.append(f"- **Latency Reduction:** {improvements['latency_reduction_percent']:.1f}%")
            report_lines.append(f"- **Pass Rate Delta:** {improvements['pass_rate_delta']:+.1f}%")
            report_lines.append(f"- **Baseline Avg Latency:** {improvements['baseline_avg_latency']:.4f}s")
            report_lines.append(f"- **Enhanced Avg Latency:** {improvements['enhanced_avg_latency']:.4f}s")
        
        report_lines.append("")
        report_lines.append("---")
        report_lines.append("")
        
        # Test Results Comparison
        report_lines.append("## Test Results Comparison")
        report_lines.append("")
        
        if self.baseline_results and self.enhanced_results:
            baseline_summary = self.baseline_results.get("summary", {})
            enhanced_summary = self.enhanced_results.get("summary", {})
            
            report_lines.append("| Metric | Baseline (Project A) | Enhanced (Project B) | Improvement |")
            report_lines.append("|--------|---------------------|---------------------|-------------|")
            report_lines.append(f"| Total Tests | {baseline_summary.get('total', 0)} | {enhanced_summary.get('total', 0)} | - |")
            report_lines.append(f"| Passed | {baseline_summary.get('passed', 0)} | {enhanced_summary.get('passed', 0)} | +{enhanced_summary.get('passed', 0) - baseline_summary.get('passed', 0)} |")
            report_lines.append(f"| Failed | {baseline_summary.get('failed', 0)} | {enhanced_summary.get('failed', 0)} | {enhanced_summary.get('failed', 0) - baseline_summary.get('failed', 0)} |")
            report_lines.append(f"| Pass Rate | {baseline_summary.get('pass_rate', 0):.1f}% | {enhanced_summary.get('pass_rate', 0):.1f}% | {improvements.get('pass_rate_delta', 0):+.1f}% |")
            report_lines.append(f"| Avg Latency | {baseline_summary.get('avg_time', 0):.4f}s | {enhanced_summary.get('avg_time', 0):.4f}s | {improvements.get('latency_reduction_percent', 0):.1f}% faster |")
            report_lines.append(f"| Total Time | {baseline_summary.get('total_time', 0):.4f}s | {enhanced_summary.get('total_time', 0):.4f}s | - |")
        
        report_lines.append("")
        report_lines.append("---")
        report_lines.append("")
        
        # Enhancement Features
        report_lines.append("## Enhancement Features Implemented")
        report_lines.append("")
        
        if improvements.get("enhancements"):
            enhancements = improvements["enhancements"]
            report_lines.append(f"- **Cache Capable Tests:** {enhancements.get('cache_capable', 0)}")
            report_lines.append(f"- **Pre-aggregation Used:** {enhancements.get('preaggregate_used', 0)}")
            report_lines.append(f"- **Layered Loading:** {enhancements.get('layered_loading', 0)}")
            report_lines.append(f"- **Freshness Tracking:** {enhancements.get('freshness_tracking', 0)}")
        
        report_lines.append("")
        report_lines.append("---")
        report_lines.append("")
        
        # Detailed Test Case Analysis
        report_lines.append("## Detailed Test Case Analysis")
        report_lines.append("")
        
        if self.baseline_results and self.enhanced_results:
            baseline_tests = {t["scenario_id"]: t for t in self.baseline_results.get("results", [])}
            enhanced_tests = {t["scenario_id"]: t for t in self.enhanced_results.get("results", [])}
            
            report_lines.append("| Test Case | Baseline Result | Enhanced Result | Latency Improvement |")
            report_lines.append("|-----------|----------------|-----------------|---------------------|")
            
            for scenario_id in sorted(baseline_tests.keys()):
                baseline = baseline_tests.get(scenario_id, {})
                enhanced = enhanced_tests.get(scenario_id, {})
                
                baseline_status = "✓ PASS" if baseline.get("passed") else "✗ FAIL"
                enhanced_status = "✓ PASS" if enhanced.get("passed") else "✗ FAIL"
                
                baseline_time = baseline.get("execution_time", 0)
                enhanced_time = enhanced.get("execution_time", 0)
                
                if baseline_time > 0:
                    improvement = ((baseline_time - enhanced_time) / baseline_time * 100)
                    improvement_str = f"{improvement:.1f}% faster" if improvement > 0 else f"{abs(improvement):.1f}% slower"
                else:
                    improvement_str = "N/A"
                
                test_name = baseline.get("test_name", scenario_id)[:40]
                
                report_lines.append(f"| {test_name} | {baseline_status} ({baseline_time:.4f}s) | {enhanced_status} ({enhanced_time:.4f}s) | {improvement_str} |")
        
        report_lines.append("")
        report_lines.append("---")
        report_lines.append("")
        
        # Edge Case Handling
        report_lines.append("## Edge Case Handling")
        report_lines.append("")
        
        if self.enhanced_results:
            error_scenarios = [t for t in self.enhanced_results.get("results", []) 
                             if t.get("expected", {}).get("has_error")]
            
            report_lines.append(f"**Error Handling Tests:** {len(error_scenarios)}")
            report_lines.append("")
            
            for test in error_scenarios:
                test_name = test.get("test_name", "Unknown")
                passed = test.get("passed", False)
                status = "✓" if passed else "✗"
                error_code = test.get("result", {}).get("error_code", "N/A")
                
                report_lines.append(f"- {status} **{test_name}**")
                report_lines.append(f"  - Expected Error Code: {test.get('expected', {}).get('error_code', 'N/A')}")
                report_lines.append(f"  - Actual Error Code: {error_code}")
                report_lines.append("")
        
        report_lines.append("---")
        report_lines.append("")
        
        # Performance Improvements
        report_lines.append("## Performance Improvements")
        report_lines.append("")
        report_lines.append("### Latency Comparison by Category")
        report_lines.append("")
        
        if self.baseline_results and self.enhanced_results:
            # Group by category
            categories = {}
            
            for test in self.baseline_results.get("results", []):
                scenario_id = test.get("scenario_id")
                category = test.get("expected", {}).get("category", "other")
                
                if category not in categories:
                    categories[category] = {"baseline": [], "enhanced": []}
                
                categories[category]["baseline"].append(test.get("execution_time", 0))
            
            for test in self.enhanced_results.get("results", []):
                scenario_id = test.get("scenario_id")
                category = test.get("expected", {}).get("category", "other")
                
                if category not in categories:
                    categories[category] = {"baseline": [], "enhanced": []}
                
                categories[category]["enhanced"].append(test.get("execution_time", 0))
            
            report_lines.append("| Category | Baseline Avg | Enhanced Avg | Improvement |")
            report_lines.append("|----------|-------------|-------------|-------------|")
            
            for category, times in sorted(categories.items()):
                baseline_avg = sum(times["baseline"]) / len(times["baseline"]) if times["baseline"] else 0
                enhanced_avg = sum(times["enhanced"]) / len(times["enhanced"]) if times["enhanced"] else 0
                
                if baseline_avg > 0:
                    improvement = ((baseline_avg - enhanced_avg) / baseline_avg * 100)
                    improvement_str = f"{improvement:.1f}%"
                else:
                    improvement_str = "N/A"
                
                report_lines.append(f"| {category} | {baseline_avg:.4f}s | {enhanced_avg:.4f}s | {improvement_str} |")
        
        report_lines.append("")
        report_lines.append("---")
        report_lines.append("")
        
        # Concurrency & Circuit Breaking
        report_lines.append("## Concurrency Control & Circuit Breaking")
        report_lines.append("")
        
        if self.enhanced_results:
            circuit_breaker_tests = [t for t in self.enhanced_results.get("results", [])
                                    if "circuit_breaker" in t.get("test_name", "").lower()]
            
            if circuit_breaker_tests:
                report_lines.append("**Circuit Breaker Tests:**")
                report_lines.append("")
                
                for test in circuit_breaker_tests:
                    test_name = test.get("test_name", "Unknown")
                    passed = test.get("passed", False)
                    status = "✓ PASS" if passed else "✗ FAIL"
                    
                    report_lines.append(f"- {status} {test_name}")
                    
                    result = test.get("result", {})
                    if result.get("error_code") == "CIRCUIT_BREAKER_TRIGGERED":
                        report_lines.append(f"  - Successfully triggered circuit breaker")
                        report_lines.append(f"  - Load State: {result.get('metadata', {}).get('load_state', 'N/A')}")
                        report_lines.append(f"  - Cost Score: {result.get('metadata', {}).get('cost_score', 'N/A')}")
                    report_lines.append("")
        
        report_lines.append("---")
        report_lines.append("")
        
        # Data Freshness Handling
        report_lines.append("## Data Freshness Handling")
        report_lines.append("")
        
        if self.enhanced_results:
            freshness_tests = [t for t in self.enhanced_results.get("results", [])
                              if "incomplete" in t.get("test_name", "").lower() or "freshness" in t.get("test_name", "").lower()]
            
            if freshness_tests:
                report_lines.append("**Freshness Tracking Tests:**")
                report_lines.append("")
                
                for test in freshness_tests:
                    test_name = test.get("test_name", "Unknown")
                    passed = test.get("passed", False)
                    status = "✓ PASS" if passed else "✗ FAIL"
                    
                    report_lines.append(f"- {status} {test_name}")
                    
                    result = test.get("result", {})
                    metadata = result.get("metadata", {})
                    
                    if "last_sync" in metadata:
                        report_lines.append(f"  - Last Sync: {metadata.get('last_sync', 'N/A')}")
                        report_lines.append(f"  - Freshness Lag: {metadata.get('freshness_lag_seconds', 'N/A')}s")
                        report_lines.append(f"  - Data Complete: {metadata.get('data_complete', 'N/A')}")
                    report_lines.append("")
        
        report_lines.append("---")
        report_lines.append("")
        
        # Export Behavior
        report_lines.append("## Export Behavior")
        report_lines.append("")
        
        if self.enhanced_results:
            export_tests = [t for t in self.enhanced_results.get("results", [])
                           if "export" in t.get("test_name", "").lower()]
            
            if export_tests:
                report_lines.append("**Export Tests:**")
                report_lines.append("")
                
                report_lines.append("| Test | Type | Status | Latency |")
                report_lines.append("|------|------|--------|---------|")
                
                for test in export_tests:
                    test_name = test.get("test_name", "Unknown")[:30]
                    passed = test.get("passed", False)
                    status = "✓" if passed else "✗"
                    export_type = test.get("result", {}).get("export_type", "N/A")
                    latency = test.get("execution_time", 0)
                    
                    report_lines.append(f"| {test_name} | {export_type} | {status} | {latency:.4f}s |")
                
                report_lines.append("")
                report_lines.append("**Key Findings:**")
                report_lines.append("- Small exports use synchronous processing for immediate response")
                report_lines.append("- Large exports queue async tasks to avoid blocking")
                report_lines.append("- Custom column selection supported")
        
        report_lines.append("")
        report_lines.append("---")
        report_lines.append("")
        
        # Conclusions
        report_lines.append("## Conclusions")
        report_lines.append("")
        
        if improvements:
            if improvements['latency_reduction_percent'] > 50:
                report_lines.append("✓ **Significant performance improvement achieved**")
            elif improvements['latency_reduction_percent'] > 20:
                report_lines.append("✓ **Moderate performance improvement achieved**")
            else:
                report_lines.append("⚠ **Limited performance improvement**")
            
            report_lines.append("")
            
            if improvements['pass_rate_delta'] >= 0:
                report_lines.append("✓ **Enhanced implementation maintains or improves test pass rate**")
            else:
                report_lines.append("⚠ **Enhanced implementation shows lower pass rate**")
            
            report_lines.append("")
            
            enhancements = improvements.get('enhancements', {})
            if enhancements.get('cache_capable', 0) > 0:
                report_lines.append("✓ **Caching successfully implemented**")
            if enhancements.get('preaggregate_used', 0) > 0:
                report_lines.append("✓ **Pre-aggregation successfully implemented**")
            if enhancements.get('layered_loading', 0) > 0:
                report_lines.append("✓ **Layered loading successfully implemented**")
            if enhancements.get('freshness_tracking', 0) > 0:
                report_lines.append("✓ **Freshness tracking successfully implemented**")
        
        report_lines.append("")
        report_lines.append("---")
        report_lines.append("")
        report_lines.append("*Report generated by automated comparison tool*")
        
        return "\n".join(report_lines)
    
    def save_report(self, output_path: str):
        """Save comparison report to file"""
        report = self.generate_markdown_report()
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)
        
        print(f"Comparison report saved to: {output_path}")


def main():
    generator = ComparisonReportGenerator()
    generator.load_results()
    
    results_dir = Path("results")
    output_path = results_dir / "compare_report.md"
    
    generator.save_report(str(output_path))
    
    print("\nComparison report generation complete!")
    print(f"View the report: {output_path}")


if __name__ == "__main__":
    main()
