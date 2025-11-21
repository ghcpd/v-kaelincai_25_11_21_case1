from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    repo_root = project_root.parent
    sys.path.insert(0, str(repo_root))
    from shared import test_harness  # type: ignore

    results_dir = project_root / "results"
    logs_dir = project_root / "logs"
    results_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)
    success = test_harness.run_test_harness(
        project_label="Project_B_EnhancedReportService",
        results_dir=results_dir,
        logs_dir=logs_dir,
    )
    if not success:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
