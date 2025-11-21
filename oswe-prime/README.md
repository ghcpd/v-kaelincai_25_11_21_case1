# Operational Report Loading & Interaction Performance Optimization - Experiments

This workspace contains two projects:

- Project_A_BaselineReportService - baseline monolithic implementation
- Project_B_EnhancedReportService - enhanced layered, cached, pre-aggregated and async export implementation

Shared assets are under `shared/` including `test_scenarios.json`.

Run instructions:

1. Prepare environment for each project (optional): run the `setup.sh` in each project.
2. Run the top-level runner script to run both projects and aggregate results:

PowerShell:

```powershell
cd c:\c\chatWorkspace
bash run_all.sh
```

After execution, aggregated results will be written to `results/`.
