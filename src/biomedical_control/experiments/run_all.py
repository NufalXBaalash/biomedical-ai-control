"""Run experiments E1-E6 and write all results.

Usage (from the project root)::

    python -m biomedical_control.experiments.run_all            # all experiments
    python -m biomedical_control.experiments.run_all E2 E4      # selected
    python -m biomedical_control.experiments.run_all --retune   # re-run tuning first

Outputs: results/raw/<E>_timeseries.csv.gz, results/raw/<E>_config.json,
results/processed/<E>_metrics.csv, results/processed/summary.csv,
results/processed/paired_tests.csv, results/tables/*.md, results/figures/*.png.
"""

from __future__ import annotations

import argparse
import dataclasses
import time

import pandas as pd

from ..evaluation.comparison import paired_tests, summarise, write_markdown_tables
from .common import RESULTS, run_condition, save_experiment, tuned_controllers
from .scenarios import ALL_EXPERIMENTS
from .tuning import FUZZY_BOUNDS, PID_BOUNDS, make_fuzzy, make_pid, tune


def _describe(cond) -> dict:
    d = {"condition": cond.condition, "patient": cond.patient, "seeds": list(cond.seeds),
         "stochastic": cond.stochastic, "meals": [dataclasses.asdict(m) for m in cond.meals.meals],
         "config": dataclasses.asdict(cond.config)}
    if hasattr(cond.params, "as_dict"):
        d["params"] = cond.params.as_dict()
    else:
        d["params"] = "time-varying schedule or per-seed factory (see scenarios.py)"
    return d


def run_experiment(key: str, include_open_loop: bool | None = None) -> pd.DataFrame:
    """Run one experiment (E1..E6) for both tuned controllers and save its outputs."""
    controllers = tuned_controllers()
    conditions = ALL_EXPERIMENTS[key]()
    ol = key in ("E1", "E2", "E3") if include_open_loop is None else include_open_loop
    rows, series = [], []
    for cond in conditions:
        r, s, _ = run_condition(cond, controllers, include_open_loop=ol and not cond.stochastic)
        rows += r
        series += s
    return save_experiment(key, rows, series, {"conditions": [_describe(c) for c in conditions]})


def retune() -> None:
    (RESULTS / "processed").mkdir(parents=True, exist_ok=True)
    for name, factory, bounds in (("PID", make_pid, PID_BOUNDS), ("Fuzzy", make_fuzzy, FUZZY_BOUNDS)):
        tune(name, factory, bounds).to_json(RESULTS / "processed" / f"tuning_{name.lower()}.json")


def main(argv: list[str] | None = None) -> None:
    import matplotlib

    matplotlib.use("Agg")  # headless figure generation for the command-line run
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("experiments", nargs="*", default=list(ALL_EXPERIMENTS))
    ap.add_argument("--retune", action="store_true")
    args = ap.parse_args(argv)
    if args.retune:
        retune()
    for key in args.experiments:
        t0 = time.time()
        run_experiment(key)
        print(f"{key} done in {time.time() - t0:.1f} s")
    frames = [pd.read_csv(p) for p in sorted((RESULTS / "processed").glob("E*_metrics.csv"))]
    allm = pd.concat(frames, ignore_index=True)
    summarise(allm).to_csv(RESULTS / "processed" / "summary.csv", index=False, float_format="%.4g")
    paired_tests(allm).to_csv(RESULTS / "processed" / "paired_tests.csv", index=False, float_format="%.4g")
    write_markdown_tables(allm, RESULTS / "tables")
    from ..visualization.plots import make_all_figures
    make_all_figures()
    print("Summary, tests, tables and figures written.")


if __name__ == "__main__":
    main()
