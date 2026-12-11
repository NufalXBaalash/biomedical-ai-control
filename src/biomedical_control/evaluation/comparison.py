"""Controller comparison: summaries and paired statistics.

* Deterministic conditions (one run per controller): values are reported directly.
* Repeated conditions (stochastic seeds, or the E5 cohort of patients): runs are
  paired by seed/patient, and the Fuzzy - PID difference is summarised by its
  median and tested with the Wilcoxon signed-rank test (two-sided). With
  simulated data, p-values are descriptive only; they say how consistent the
  difference is across seeds/patients, not anything about real patients.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

KEY_METRICS = ("tir", "tbr_total", "tbr2", "tar_total", "tar2", "rmse", "mae", "g_min", "g_max",
               "control_mean_abs_change", "total_insulin_u", "suspension_min")

LABELS = {
    "tir": "TIR 3.9-10 (%)", "tbr_total": "TBR <3.9 (%)", "tbr2": "TBR <3.0 (%)",
    "tar_total": "TAR >10 (%)", "tar2": "TAR >13.9 (%)", "rmse": "RMSE (mmol/L)", "mae": "MAE (mmol/L)",
    "g_min": "Min G (mmol/L)", "g_max": "Max G (mmol/L)", "control_mean_abs_change": "Mean |Δu| (U/h)",
    "total_insulin_u": "Insulin (U)", "suspension_min": "Suspended (min)",
    "settling_time_min": "Settling time (min)",
}


def summarise(metrics: pd.DataFrame) -> pd.DataFrame:
    """Mean, SD, median, n per experiment x condition x controller for the key metrics."""
    g = metrics.groupby(["experiment", "condition", "controller"], sort=False)
    parts = []
    for m in KEY_METRICS:
        agg = g[m].agg(["mean", "std", "median", "count"]).add_prefix(f"{m}_")
        parts.append(agg)
    return pd.concat(parts, axis=1).reset_index()


def paired_tests(metrics: pd.DataFrame, a: str = "PID", b: str = "Fuzzy") -> pd.DataFrame:
    """Paired Fuzzy - PID comparison for every condition with >= 6 paired runs."""
    rows = []
    df = metrics.copy()
    df["unit"] = df["seed"].astype(str) + "|" + df["patient"].astype(str)
    for (exp, cond), sub in df.groupby(["experiment", "condition"], sort=False):
        pa = sub[sub.controller == a].set_index("unit")
        pb = sub[sub.controller == b].set_index("unit")
        units = pa.index.intersection(pb.index)
        if len(units) < 6:
            continue
        for m in KEY_METRICS:
            d = (pb.loc[units, m] - pa.loc[units, m]).to_numpy(float)
            if np.allclose(d, 0):
                p = 1.0
            else:
                p = float(wilcoxon(d, zero_method="wilcox", alternative="two-sided").pvalue)
            rows.append({"experiment": exp, "condition": cond, "metric": m, "n": len(units),
                         f"{a}_median": float(pa.loc[units, m].median()),
                         f"{b}_median": float(pb.loc[units, m].median()),
                         "median_diff_fuzzy_minus_pid": float(np.median(d)),
                         "fuzzy_better_fraction": float(np.mean(_better(m, d))), "wilcoxon_p": p})
    return pd.DataFrame(rows)


def _better(metric: str, d: np.ndarray) -> np.ndarray:
    """True where Fuzzy is better than PID for this metric (higher TIR/g_min better; lower otherwise)."""
    return d > 0 if metric in ("tir", "g_min") else d < 0


def comparison_table(metrics: pd.DataFrame, experiment: str,
                     cols=("tir", "tbr_total", "tbr2", "tar_total", "rmse", "g_min", "g_max",
                           "total_insulin_u", "suspension_min")) -> pd.DataFrame:
    """Wide table: rows condition x controller; repeated runs shown as mean ± SD."""
    sub = metrics[metrics.experiment == experiment]
    out = []
    for (cond, ctrl), grp in sub.groupby(["condition", "controller"], sort=False):
        row = {"condition": cond, "controller": ctrl}
        for c in cols:
            v = grp[c]
            row[LABELS[c]] = f"{v.mean():.2f}" if len(v) == 1 else f"{v.mean():.2f} ± {v.std():.2f}"
        out.append(row)
    return pd.DataFrame(out)


def write_markdown_tables(metrics: pd.DataFrame, out_dir: Path) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for exp in sorted(metrics.experiment.unique()):
        t = comparison_table(metrics, exp)
        t.to_csv(out_dir / f"{exp}_table.csv", index=False)
        (out_dir / f"{exp}_table.md").write_text(t.to_markdown(index=False), encoding="utf-8")
    tests = paired_tests(metrics)
    if not tests.empty:
        sel = tests[tests.metric.isin(["tir", "tbr_total", "tar_total", "rmse", "control_mean_abs_change"])]
        (out_dir / "paired_tests.md").write_text(sel.to_markdown(index=False, floatfmt=".3g"), encoding="utf-8")
