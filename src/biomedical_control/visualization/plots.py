"""Figures for notebooks, paper and presentation.

Colour choices follow a validated categorical palette: PID = blue (#257de0),
Fuzzy = orange (#f47230), open loop = grey. Glucose-range breakdowns use a
diverging red (below range) / grey (in range) / blue (above range) scheme.
Every multi-series figure has a legend; glucose and insulin are drawn in
separate panels (never two y-scales on one axis).

All figures show SIMULATION results of the Hovorka model.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

COLORS = {"PID": "#257de0", "Fuzzy": "#f47230", "Open loop": "#8a8a8a"}
RANGE_COLORS = {"tbr2": "#a3282a", "tbr1": "#ec8c8c", "tir": "#d9d9d9", "tar1": "#84b9f3", "tar2": "#1757ac"}
RANGE_LABELS = {"tbr2": "<3.0", "tbr1": "3.0–3.9", "tir": "3.9–10.0 (in range)", "tar1": "10.0–13.9", "tar2": ">13.9"}
TEXT = "#191919"
MUTED = "#666666"
ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "results"
FIG = RESULTS / "figures"

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 160, "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "axes.edgecolor": "#bdbdbd", "axes.labelcolor": TEXT, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.grid": True, "grid.color": "#ececec", "grid.linewidth": 0.8, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "lines.linewidth": 1.8,
})


def _save(fig, name: str, out: Path | None = None) -> Path:
    out = out or FIG
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{name}.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


def _target_band(ax):
    ax.axhspan(3.9, 10.0, color="#f2f2f2", zorder=0, lw=0)
    ax.axhline(3.9, color="#c94a4a", lw=0.8, ls="--", zorder=1)
    ax.text(0.003, 3.9, " 3.9", color=MUTED, fontsize=7, va="bottom", transform=ax.get_yaxis_transform())
    ax.text(0.003, 10.0, " 10.0", color=MUTED, fontsize=7, va="bottom", transform=ax.get_yaxis_transform())


def load_timeseries(exp: str) -> pd.DataFrame:
    return pd.read_csv(RESULTS / "raw" / f"{exp}_timeseries.csv.gz")


def load_metrics() -> pd.DataFrame:
    return pd.concat([pd.read_csv(p) for p in sorted((RESULTS / "processed").glob("E*_metrics.csv"))],
                     ignore_index=True)


def plot_trajectories(ts: pd.DataFrame, condition: str, title: str, controllers=("Open loop", "PID", "Fuzzy"),
                      seed=None, show_meals=True):
    """Two stacked panels sharing time: plasma glucose (top) and delivered insulin (bottom)."""
    sub = ts[ts.condition == condition]
    if seed is not None:
        sub = sub[sub.seed == seed]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.2, 4.6), sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
    _target_band(a1)
    for c in controllers:
        d = sub[sub.controller == c]
        if d.empty:
            continue
        h = d.t_min / 60
        a1.plot(h, d.plasma_glucose, color=COLORS[c], label=c, lw=1.4 if c == "Open loop" else 1.8)
        if c != "Open loop":
            a2.step(h, d.delivered_u_h + d.bolus_u * 12, where="post", color=COLORS[c], label=c, lw=1.3)
    if show_meals:
        any_c = sub[sub.controller == sub.controller.iloc[0]]
        starts = any_c.t_min[(any_c.carbs_g_min > 0) & (any_c.carbs_g_min.shift(fill_value=0) == 0)] / 60
        for s in starts:
            a1.axvline(s, color="#bdbdbd", lw=0.8, zorder=0)
            a1.text(s, 0.98, " meal", transform=a1.get_xaxis_transform(), fontsize=7, color=MUTED, va="top")
    a1.set_ylabel("Plasma glucose (mmol/L)")
    a1.set_title(title, loc="left", color=TEXT)
    a1.legend(loc="upper left", ncol=3)
    a2.set_ylabel("Insulin (U/h)")
    a2.set_xlabel("Time (h)")
    fig.align_ylabels()
    return fig


def plot_error(ts: pd.DataFrame, condition: str, setpoint: float = 6.5, title: str = ""):
    sub = ts[ts.condition == condition]
    fig, ax = plt.subplots(figsize=(7.2, 2.6))
    ax.axhline(0, color="#bdbdbd", lw=0.8)
    for c in ("PID", "Fuzzy"):
        d = sub[sub.controller == c]
        ax.plot(d.t_min / 60, d.plasma_glucose - setpoint, color=COLORS[c], label=c)
    ax.set_ylabel("G − setpoint (mmol/L)")
    ax.set_xlabel("Time (h)")
    ax.set_title(title, loc="left")
    ax.legend(loc="upper right", ncol=2)
    return fig


def plot_range_distribution(rows: pd.DataFrame, title: str):
    """Horizontal stacked bars of time in each glucose range. ``rows`` has columns label + range metrics (%)."""
    fig, ax = plt.subplots(figsize=(7.2, 0.45 * len(rows) + 1.2))
    y = np.arange(len(rows))[::-1]
    left = np.zeros(len(rows))
    for key in ("tbr2", "tbr1", "tir", "tar1", "tar2"):
        vals = rows[key].to_numpy(float)
        ax.barh(y, vals, left=left, color=RANGE_COLORS[key], edgecolor="white", linewidth=1.5, height=0.62,
                label=RANGE_LABELS[key])
        for yi, l, v in zip(y, left, vals):
            if v >= 6:
                ax.text(l + v / 2, yi, f"{v:.0f}", ha="center", va="center", fontsize=7.5,
                        color="white" if key in ("tbr2", "tar2") else TEXT)
        left += vals
    ax.set_yticks(y, rows["label"])
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of time (mmol/L ranges, Battelino et al. 2019)")
    ax.grid(axis="y", visible=False)
    ax.set_title(title, loc="left")
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.32 if len(rows) < 4 else -0.15), fontsize=7.5)
    return fig


def plot_metric_bars(metrics: pd.DataFrame, experiment: str, condition: str,
                     cols=("tir", "tbr_total", "tar_total", "rmse", "control_mean_abs_change")):
    from ..evaluation.comparison import LABELS

    sub = metrics[(metrics.experiment == experiment) & (metrics.condition == condition)]
    fig, axes = plt.subplots(1, len(cols), figsize=(7.4, 2.4))
    for ax, c in zip(axes, cols):
        vals = [sub[sub.controller == k][c].mean() for k in ("PID", "Fuzzy")]
        bars = ax.bar(["PID", "Fuzzy"], vals, color=[COLORS["PID"], COLORS["Fuzzy"]], width=0.6)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.2f}" if v < 10 else f"{v:.1f}", ha="center",
                    va="bottom", fontsize=7.5, color=TEXT)
        ax.set_title(LABELS[c], fontsize=8)
        ax.grid(axis="x", visible=False)
        ax.margins(y=0.18)
    fig.tight_layout()
    return fig


def plot_paired_box(metrics: pd.DataFrame, experiment: str, cols=("tir", "tbr_total"), conditions=None,
                    title: str = ""):
    """Per-condition distributions (box + jittered points) for both controllers."""
    from ..evaluation.comparison import LABELS

    sub = metrics[metrics.experiment == experiment]
    conds = conditions or list(dict.fromkeys(sub.condition))
    fig, axes = plt.subplots(1, len(cols), figsize=(7.4, 3.0))
    rng = np.random.default_rng(0)
    for ax, c in zip(np.atleast_1d(axes), cols):
        for i, cond in enumerate(conds):
            for j, k in enumerate(("PID", "Fuzzy")):
                v = sub[(sub.condition == cond) & (sub.controller == k)][c].to_numpy(float)
                x = i + (j - 0.5) * 0.36
                ax.boxplot(v, positions=[x], widths=0.28, showfliers=False, patch_artist=True,
                           boxprops=dict(facecolor="white", edgecolor=COLORS[k]),
                           medianprops=dict(color=COLORS[k], lw=2), whiskerprops=dict(color=COLORS[k]),
                           capprops=dict(color=COLORS[k]))
                ax.scatter(x + rng.uniform(-0.07, 0.07, v.size), v, s=9, color=COLORS[k], alpha=0.55,
                           label=k if i == 0 else None, zorder=3)
        ax.set_xticks(range(len(conds)), conds, rotation=20, ha="right", fontsize=7.5)
        ax.set_title(LABELS[c], loc="left", fontsize=9)
        ax.grid(axis="x", visible=False)
    np.atleast_1d(axes)[0].legend(loc="best")
    fig.suptitle(title, x=0.01, ha="left", fontsize=10)
    fig.tight_layout()
    return fig


def plot_sensitivity_sweep(metrics: pd.DataFrame, cols=("tir", "tbr_total", "tar_total")):
    from ..evaluation.comparison import LABELS

    sub = metrics[(metrics.experiment == "E5") & metrics.condition.str.startswith("SI_x")].copy()
    sub["factor"] = sub.condition.str.replace("SI_x", "").astype(float)
    fig, axes = plt.subplots(1, len(cols), figsize=(7.4, 2.6))
    for ax, c in zip(axes, cols):
        for k in ("PID", "Fuzzy"):
            d = sub[sub.controller == k].sort_values("factor")
            ax.plot(d.factor, d[c], marker="o", ms=5, color=COLORS[k], label=k)
        ax.set_xlabel("Insulin sensitivity × nominal")
        ax.set_title(LABELS[c], loc="left", fontsize=9)
    axes[0].legend()
    fig.tight_layout()
    return fig


def plot_grouped_bars(metrics: pd.DataFrame, experiment: str, cols=("tir", "tbr_total"), title=""):
    from ..evaluation.comparison import LABELS

    sub = metrics[metrics.experiment == experiment]
    conds = list(dict.fromkeys(sub.condition))
    fig, axes = plt.subplots(len(cols), 1, figsize=(7.4, 2.3 * len(cols)), sharex=True)
    x = np.arange(len(conds))
    for ax, c in zip(np.atleast_1d(axes), cols):
        for j, k in enumerate(("PID", "Fuzzy")):
            vals = [sub[(sub.condition == cd) & (sub.controller == k)][c].mean() for cd in conds]
            ax.bar(x + (j - 0.5) * 0.38, vals, width=0.36, color=COLORS[k], label=k)
        ax.set_title(LABELS[c], loc="left", fontsize=9)
        ax.grid(axis="x", visible=False)
    ax.set_xticks(x, conds, rotation=20, ha="right", fontsize=7.5)
    np.atleast_1d(axes)[0].legend(ncol=2)
    fig.suptitle(title, x=0.01, ha="left", fontsize=10)
    fig.tight_layout()
    return fig


def plot_tuning_convergence():
    fig, ax = plt.subplots(figsize=(5.0, 2.8))
    for name in ("pid", "fuzzy"):
        d = json.loads((RESULTS / "processed" / f"tuning_{name}.json").read_text())
        label = d["controller"]
        ax.plot(np.arange(1, len(d["history"]) + 1), d["history"], marker="o", ms=3, color=COLORS[label],
                label=f"{label} (final J = {d['objective']:.2f})")
    ax.set_yscale("log")
    ax.set_xlabel("Differential-evolution generation")
    ax.set_ylabel("Best objective J (training day)")
    ax.legend()
    return fig


def plot_membership_functions():
    from ..controllers.fuzzy_controller import build_fuzzy_system

    _, err, rate, out = build_fuzzy_system()
    fig, axes = plt.subplots(1, 3, figsize=(7.6, 2.3))
    shades = ["#1757ac", "#519ced", "#8a8a8a", "#f4a37a", "#c1501b", "#8f3510", "#5e230a"]
    for ax, var, title in ((axes[0], err, "Glucose error (normalised)"), (axes[1], rate, "Trend (normalised)"),
                           (axes[2], out, "Output y")):
        terms = list(var.terms)
        cols = shades[:5] if len(terms) == 5 else ["#1757ac", "#519ced", "#9dc8f7", "#8a8a8a", "#f4a37a",
                                                   "#e76624", "#8f3510"]
        for t, col in zip(terms, cols):
            ax.plot(var.universe, var[t].mf, color=col, lw=1.6, label=t)
        ax.set_title(title, loc="left", fontsize=9)
        ax.set_ylim(-0.03, 1.08)
    axes[0].set_ylabel("Membership")
    axes[2].legend(fontsize=6.5, ncol=2, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    fig.tight_layout()
    return fig


def plot_control_surface():
    from ..controllers.fuzzy_controller import control_surface

    e, r, Y = control_surface()
    fig, ax = plt.subplots(figsize=(4.8, 3.8))
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("div", ["#a3282a", "#efefef", "#1757ac"])
    im = ax.contourf(r, e, Y, levels=np.linspace(-1, 1, 21), cmap=cmap)
    ax.contour(r, e, Y, levels=[0], colors=TEXT, linewidths=0.8)
    fig.colorbar(im, ax=ax, label="Output y (−1 = insulin off, 0 = basal, +1 = basal + Gu)")
    ax.set_xlabel("Trend (normalised)")
    ax.set_ylabel("Glucose error (normalised)")
    ax.set_title("Fuzzy control surface", loc="left")
    ax.grid(False)
    return fig


def make_all_figures() -> list[Path]:
    m = load_metrics()
    out = []
    e1, e2, e3 = load_timeseries("E1"), load_timeseries("E2"), load_timeseries("E3")
    out.append(_save(plot_trajectories(e1, "start_10mmol", "E1 baseline: correction from 10 mmol/L, no meals",
                                       show_meals=False), "E1_baseline_trajectories"))
    out.append(_save(plot_trajectories(e2, "three_unannounced_meals",
                                       "E2: three unannounced meals (50/70/80 g), nominal patient"),
                     "E2_meal_trajectories"))
    out.append(_save(plot_error(e2, "three_unannounced_meals", title="E2: tracking error over time"),
                     "E2_error"))
    out.append(_save(plot_metric_bars(m, "E2", "three_unannounced_meals"), "E2_metric_bars"))
    for cond in dict.fromkeys(e3.condition):
        out.append(_save(plot_trajectories(e3, cond, f"E3: {cond.replace('_', ' ')}"), f"E3_{cond}"))
    out.append(_save(plot_grouped_bars(m, "E3", ("tir", "tbr_total", "tar_total"), "E3 meal scenarios"),
                     "E3_bars"))
    out.append(_save(plot_paired_box(m, "E4", ("tir", "tbr_total", "control_mean_abs_change"),
                                     title="E4 sensor noise (30 paired seeds per level)"), "E4_noise_box"))
    out.append(_save(plot_sensitivity_sweep(m), "E5_sensitivity_sweep"))
    out.append(_save(plot_paired_box(m, "E5", ("tir", "tbr_total", "tar_total"), conditions=["cohort"],
                                     title="E5 cohort of 30 sampled virtual patients"), "E5_cohort_box"))
    out.append(_save(plot_grouped_bars(m, "E6", ("tir", "tbr_total", "tar_total"), "E6 unexpected disturbances"),
                     "E6_bars"))
    rows = []
    for exp, cond, lab in (("E2", "three_unannounced_meals", "E2 meals"), ("E4", "cv10", "E4 noise CV 10%"),
                           ("E5", "cohort", "E5 cohort"), ("E6", "intra_patient_oscillation", "E6 oscillation")):
        for k in ("PID", "Fuzzy"):
            s = m[(m.experiment == exp) & (m.condition == cond) & (m.controller == k)]
            rows.append({"label": f"{lab} · {k}", **{c: s[c].mean() for c in RANGE_COLORS}})
    out.append(_save(plot_range_distribution(pd.DataFrame(rows), "Time in glucose ranges (mean over runs)"),
                     "range_distribution"))
    out.append(_save(plot_tuning_convergence(), "tuning_convergence"))
    out.append(_save(plot_membership_functions(), "fuzzy_membership_functions"))
    out.append(_save(plot_control_surface(), "fuzzy_control_surface"))
    return out
