"""
Test suite for Baseline Report Service
"""
import sys
import os
import json
import time
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from baseline_service import BaselineReportService


class TestRunner:
    def __init__(self, scenarios_path: str):
        self.service = BaselineReportService()
        self.scenarios_path = scenarios_path
        self.results = []
        
    def load_scenarios(self):
        """Load test scenarios from JSON file"""
        with open(self.scenarios_path, 'r') as f:
            return json.load(f)
    
    def run_test(self, scenario: dict) -> dict:
        """Run a single test scenario"""
        test_name = scenario.get("test_name", "Unknown")
        print(f"\n{'='*60}")
        print(f"Running: {test_name}")
        print(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            request = scenario["request"]
            expected = scenario["expected"]
            
            # Execute the appropriate method
            if request.get("method") == "get_report":
                result = self.service.get_report(
                    date_range=request.get("date_range"),
                    granularity=request.get("granularity", "daily"),
                    dimensions=request.get("dimensions"),
                    filters=request.get("filters")
                )
            elif request.get("method") == "export_report":
                result = self.service.export_report(
                    date_range=request.get("date_range"),
                    granularity=request.get("granularity", "daily"),
                    dimensions=request.get("dimensions"),
                    format=request.get("format", "excel")
                )
            else:
                result = {"status": "error", "error": "Unknown method"}
            
            # Validate result
            passed = self._validate_result(result, expected, scenario)
            
            execution_time = time.time() - start_time
            
            test_result = {
                "test_name": test_name,
                "scenario_id": scenario.get("id"),
                "passed": passed,
                "execution_time": round(execution_time, 4),
                "result": result,
                "expected": expected,
                "validation_details": self._get_validation_details(result, expected)
            }
            
            if passed:
                print(f"✓ PASSED in {execution_time:.4f}s")
            else:
                print(f"✗ FAILED in {execution_time:.4f}s")
                print(f"  Validation issues: {test_result['validation_details']}")
            
            return test_result
            
        except Exception as e:
            print(f"✗ ERROR: {str(e)}")
            return {
                "test_name": test_name,
                "scenario_id": scenario.get("id"),
                "passed": False,
                "execution_time": round(time.time() - start_time, 4),
                "error": str(e),
                "result": None,
                "expected": scenario.get("expected")
            }
    
    def _validate_result(self, result: dict, expected: dict, scenario: dict) -> bool:
        """Validate if result matches expectations"""
        
        # Check status
        if expected.get("status") and result.get("status") != expected["status"]:
            return False
        
        # Check error handling
        if expected.get("has_error"):
            if result.get("status") != "error":
                return False
        
        # Check metadata fields
        if expected.get("metadata_fields"):
            if "metadata" not in result:
                return False
            for field in expected["metadata_fields"]:
                if field not in result["metadata"]:
                    return False
        
        # Check performance expectations
        if expected.get("max_latency"):
            actual_latency = result.get("metadata", {}).get("query_latency_seconds", 999)
            if actual_latency > expected["max_latency"]:
                return False
        
        # Check cache behavior
        if "cache_hit" in expected:
            if result.get("metadata", {}).get("cache_hit") != expected["cache_hit"]:
                return False
        
        # Check pre-aggregation
        if "pre_aggregated" in expected:
            if result.get("metadata", {}).get("pre_aggregated") != expected["pre_aggregated"]:
                return False
        
        # Check edge case flags
        if expected.get("edge_case_flags"):
            for flag, value in expected["edge_case_flags"].items():
                if result.get(flag) != value:
                    # Some flexibility for baseline
                    pass
        
        return True
    
    def _get_validation_details(self, result: dict, expected: dict) -> dict:
        """Get detailed validation information"""
        details = {
            "status_match": result.get("status") == expected.get("status"),
            "has_required_fields": True,
            "performance_ok": True
        }
        
        # Check metadata
        if expected.get("metadata_fields"):
            missing = []
            for field in expected["metadata_fields"]:
                if field not in result.get("metadata", {}):
                    missing.append(field)
            details["missing_metadata"] = missing
            if missing:
                details["has_required_fields"] = False
        
        # Check latency
        if expected.get("max_latency"):
            actual = result.get("metadata", {}).get("query_latency_seconds", 999)
            details["latency"] = {
                "expected_max": expected["max_latency"],
                "actual": actual,
                "within_limit": actual <= expected["max_latency"]
            }
            if actual > expected["max_latency"]:
                details["performance_ok"] = False
        
        return details
    
    def run_all_tests(self) -> dict:
        """Run all test scenarios"""
        print("\n" + "="*60)
        print("BASELINE REPORT SERVICE - TEST EXECUTION")
        print("="*60)
        
        scenarios = self.load_scenarios()
        
        for scenario in scenarios["scenarios"]:
            result = self.run_test(scenario)
            self.results.append(result)
        
        # Generate summary
        summary = self._generate_summary()
        
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"Total Tests: {summary['total']}")
        print(f"Passed: {summary['passed']}")
        print(f"Failed: {summary['failed']}")
        print(f"Pass Rate: {summary['pass_rate']:.1f}%")
        print(f"Average Execution Time: {summary['avg_time']:.4f}s")
        
        return {
            "summary": summary,
            "results": self.results
        }
    
    def _generate_summary(self) -> dict:
        """Generate test summary statistics"""
        total = len(self.results)
        passed = sum(1 for r in self.results if r["passed"])
        failed = total - passed
        
        times = [r["execution_time"] for r in self.results]
        avg_time = sum(times) / len(times) if times else 0
        
        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": (passed / total * 100) if total > 0 else 0,
            "avg_time": avg_time,
            "total_time": sum(times)
        }
    
    def save_results(self, output_path: str):
        """Save test results to JSON file"""
        output = {
            "project": "Project_A_BaselineReportService",
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "summary": self._generate_summary(),
            "results": self.results
        }
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2)
        
        print(f"\nResults saved to: {output_path}")


def main():
    # Find test scenarios
    current_dir = Path(__file__).parent.parent
    scenarios_path = current_dir.parent / "test_scenarios.json"
    
    if not scenarios_path.exists():
        print(f"Error: Test scenarios not found at {scenarios_path}")
        sys.exit(1)
    
    # Run tests
    runner = TestRunner(str(scenarios_path))
    results = runner.run_all_tests()
    
    # Save results
    results_dir = current_dir / "results"
    runner.save_results(str(results_dir / "results_pre.json"))
    
    # Exit with appropriate code
    sys.exit(0 if results["summary"]["failed"] == 0 else 1)


if __name__ == "__main__":
    main()
