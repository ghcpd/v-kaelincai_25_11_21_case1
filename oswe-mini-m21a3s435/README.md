Operational Report Service Comparison

Two projects included:
- Project_A_BaselineReportService
- Project_B_EnhancedReportService

Shared artifacts:
- test_scenarios.json
- run_all.sh
- compare_results.py

How to run:
1. (Optional) For each project run setup.sh to create venv and install dependencies.
2. From workspace root run: bash run_all.sh
3. See results/compare_report.md for summary and project-level results in Project_*/results/

Note: The services are simulated and tests are deterministic so they can be run without external systems.
