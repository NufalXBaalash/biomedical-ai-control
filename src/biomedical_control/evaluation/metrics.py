"""Performance metrics (definitions: research/methodology.md section 5).

All glucose metrics are computed on simulated **plasma** glucose sampled on the
control grid (every 5 min). Glucose ranges follow the International Consensus
on Time in Range (Battelino et al. 2019), which defines them for CGM data in
clinical care; applying them to simulated plasma glucose is a research use.

Thresholds (mmol/L): 3.0 (54 mg/dL), 3.9 (70), 10.0 (180), 13.9 (250).
Each sample is one 5-min interval, so percentages of samples = percentages of time.

Low tracking error is NOT evidence of safety; always read TBR alongside it.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

TBR2_MAX = 3.0    # < 3.0 mmol/L: level 2 hypoglycaemia
TBR1_MAX = 3.9    # < 3.9 mmol/L: below range
TIR_MAX = 10.0    # 3.9 <= G <= 10.0: in range
TAR2_MIN = 13.9   # > 13.9 mmol/L: level 2 hyperglycaemia


def _arr(x) -> np.ndarray:
    a = np.asarray(x, dtype=float)
    if a.ndim != 1 or a.size == 0:
        raise ValueError("Expected a non-empty 1-D array")
    if not np.all(np.isfinite(a)):
        raise ValueError("Glucose values must be finite")
    return a


def mae(g, setpoint: float) -> float:
    """MAE = (1/N) * sum |G_k - G_sp|   (mmol/L)."""
    return float(np.mean(np.abs(_arr(g) - setpoint)))


def rmse(g, setpoint: float) -> float:
    """RMSE = sqrt((1/N) * sum (G_k - G_sp)^2)   (mmol/L)."""
    return float(np.sqrt(np.mean((_arr(g) - setpoint) ** 2)))


def percent_time(g, lo: float = -np.inf, hi: float = np.inf, lo_inclusive=True, hi_inclusive=True) -> float:
    """Percentage of samples with lo (<= or <) G (<= or <) hi."""
    a = _arr(g)
    lo_ok = a >= lo if lo_inclusive else a > lo
    hi_ok = a <= hi if hi_inclusive else a < hi
    return float(100.0 * np.mean(lo_ok & hi_ok))


def time_in_range(g) -> float:
    """TIR: % of time with 3.9 <= G <= 10.0 mmol/L."""
    return percent_time(g, TBR1_MAX, TIR_MAX)


def time_below_range(g) -> tuple[float, float]:
    """(TBR level 1: 3.0 <= G < 3.9, TBR level 2: G < 3.0), in %."""
    return (percent_time(g, TBR2_MAX, TBR1_MAX, True, False),
            percent_time(g, hi=TBR2_MAX, hi_inclusive=False))


def time_above_range(g) -> tuple[float, float]:
    """(TAR level 1: 10.0 < G <= 13.9, TAR level 2: G > 13.9), in %."""
    return (percent_time(g, TIR_MAX, TAR2_MIN, False, True),
            percent_time(g, lo=TAR2_MIN, lo_inclusive=False))


def settling_time(t, g, setpoint: float, band: float = 0.5) -> float:
    """First time after which |G - G_sp| <= band for the rest of the window (min, from t[0]).

    Returns NaN if the trajectory never settles. ``band`` = 0.5 mmol/L is an assumption.
    """
    t, a = _arr(t), _arr(g)
    outside = np.abs(a - setpoint) > band
    if not outside.any():
        return 0.0
    last_out = int(np.flatnonzero(outside)[-1])
    if last_out == len(a) - 1:
        return float("nan")
    return float(t[last_out + 1] - t[0])


def control_variability(u) -> tuple[float, float]:
    """(mean |u_k - u_{k-1}|, SD of u) in U/h."""
    a = np.asarray(u, float)
    return (float(np.mean(np.abs(np.diff(a)))) if a.size > 1 else 0.0, float(np.std(a)))


@dataclass
class MetricSet:
    mae: float
    rmse: float
    tir: float
    tbr1: float
    tbr2: float
    tbr_total: float
    tar1: float
    tar2: float
    tar_total: float
    g_min: float
    g_max: float
    g_mean: float
    g_cv: float
    control_mean_abs_change: float
    control_sd: float
    total_insulin_u: float
    suspension_min: float
    fallback_min: float
    settling_time_min: float = float("nan")

    def as_dict(self) -> dict[str, float]:
        return asdict(self)


def compute_metrics(result, start_min: float = 0.0, end_min: float | None = None) -> MetricSet:
    """All standard metrics for a :class:`SimulationResult` over [start_min, end_min)."""
    t = result.t
    mask = t >= start_min
    if end_min is not None:
        mask &= t < end_min
    g = result.plasma_glucose[mask]
    dt = float(t[1] - t[0]) if len(t) > 1 else 0.0
    tbr1, tbr2 = time_below_range(g)
    tar1, tar2 = time_above_range(g)
    u = result.delivered[mask]
    var_change, var_sd = control_variability(u)
    return MetricSet(
        mae=mae(g, result.setpoint), rmse=rmse(g, result.setpoint), tir=time_in_range(g),
        tbr1=tbr1, tbr2=tbr2, tbr_total=tbr1 + tbr2, tar1=tar1, tar2=tar2, tar_total=tar1 + tar2,
        g_min=float(g.min()), g_max=float(g.max()), g_mean=float(g.mean()),
        g_cv=float(100.0 * g.std() / g.mean()),
        control_mean_abs_change=var_change, control_sd=var_sd,
        total_insulin_u=float(np.sum(u) * dt / 60.0 + np.sum(result.bolus_u[mask])),
        suspension_min=float(np.sum(result.suspended[mask]) * dt),
        fallback_min=float(np.sum(result.fallback[mask]) * dt),
        settling_time_min=settling_time(t[mask], g, result.setpoint),
    )


def postprandial_peak(result, meal_time: float, window_min: float = 240.0) -> tuple[float, float]:
    """(peak rise above pre-meal glucose in mmol/L, time to peak in min) within ``window_min`` after a meal."""
    t, g = result.t, result.plasma_glucose
    pre_idx = int(np.searchsorted(t, meal_time))
    pre = g[max(pre_idx, 0)] if pre_idx < len(g) else g[-1]
    m = (t >= meal_time) & (t < meal_time + window_min)
    if not m.any():
        return float("nan"), float("nan")
    k = int(np.argmax(g[m]))
    return float(g[m][k] - pre), float(t[m][k] - meal_time)
