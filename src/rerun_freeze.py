"""Re-run every analysis on one frozen copy of the data, in order. Stops at the first failure.

    git -C data_repo worktree add ../data_frozen_X data-freeze-YYYY-MM-DD
    echo data-freeze-YYYY-MM-DD > docs/freeze.txt
    python src/rerun_freeze.py data_frozen_X

Archive the previous results first (copy them into docs/archive/). The written findings are NOT generated:
update them by hand from the new results files.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = "dbt/target/valenbisi.duckdb"


def steps(data: str, rscript: str) -> list[list[str]]:
    py = sys.executable
    dbt = shutil.which("dbt") or str(Path(py).parent / "dbt")
    forecast = [[py, "src/forecast/evaluate.py", "--db", DB, "--out", f"docs/{name}.md", "--horizon", h]
                for h, name in (("1", "forecast_results"), ("3", "forecast_results_h3"), ("6", "forecast_results_h6"))]
    return [
        [dbt, "build", "--project-dir", "dbt", "--profiles-dir", "dbt", "--vars", f"{{data_root: {data}}}"],
        [py, "src/audit/run_audit.py", "--data", data, "--out", "docs/data_integrity_results.md", "--dbt-db", DB],
        [py, "src/analysis/service_level.py", "--db", DB, "--out", "docs/service_level_results.md", "--cache", "reports/_cache"],
        [py, "src/analysis/segmentation_stability.py", "--db", DB, "--out", "docs/segmentation_results.md"],
        *forecast,
        [py, "src/simulate/run_empirical.py", "--db", DB, "--out", "docs/simulation_results.md"],
        [py, "src/simulate/jump_sensitivity.py", "--db", DB, "--out", "docs/simulation_jump_sensitivity.md"],
        [py, "src/export_marts.py", "--db", DB, "--out", "dashboard/data"],
        [py, "src/atlas/build_data.py"],
        [py, "src/atlas/animate_day.py"],
        [py, "src/atlas/build_more.py"],
        [py, "src/atlas/animate_compare.py"],
        [rscript, "analysis/plot_service_level.R"],
        [rscript, "analysis/plot_model_results.R"],
        [rscript, "docs/atlas/figures.R"],
        [rscript, "docs/atlas/figures_more.R"],
        [rscript, "docs/atlas/knit.R"],
        [rscript, "analysis/make_social_preview.R"],
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("data", help="folder holding the frozen parquet data, e.g. data_frozen_80d")
    ap.add_argument("--rscript", default=shutil.which("Rscript") or r"C:\Program Files\R\R-4.5.2\bin\Rscript.exe")
    a = ap.parse_args()
    env = {**os.environ, "PYTHONUTF8": "1"}
    for cmd in steps(a.data, a.rscript):
        label = " ".join(Path(c).name if os.sep in c or "/" in c else c for c in cmd[:2])
        print(f"== {label}", flush=True)
        done = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if done.returncode:
            print(done.stdout[-3000:], done.stderr[-3000:], sep="\n")
            return done.returncode
    print("== all done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
