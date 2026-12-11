"""Mamdani fuzzy logic glucose controller (scikit-fuzzy).

Inputs
------
* **Glucose error** e = G - G_sp, normalised to [-1, 1] *asymmetrically*:
  below the setpoint e_n = (G - G_sp) / (G_sp - 3.9), so e_n = -1 exactly at the
  level-1 hypoglycaemia threshold 3.9 mmol/L (Battelino et al. 2019) - this anchor
  is fixed, not tuned; above the setpoint e_n = (G - G_sp) / Ge with Ge tuned.
* **Glucose trend** r (mmol/L/min) from the shared trend estimator, normalised
  r_n = r / Gr with Gr tuned. Both inputs are clipped to [-1, 1].

Output
------
y in [-1, 1], mapped to insulin (U/h)::

    y < 0:  u = u_basal * (1 + y)      (y = -1 -> insulin off)
    y >= 0: u = u_basal + y * Gu       (Gu tuned, U/h)

so the "ZE" output is exactly the basal rate.

Linguistic terms: NB, NS, ZE, PS, PB for both inputs ("very low / low / at
target / high / very high" and "falling fast / falling / steady / rising /
rising fast"); NB, NM, NS, ZE, PS, PM, PB for the output ("stop / much less /
less / basal / more / much more / maximum").

Rule base (rows: error, columns: trend)::

            NB   NS   ZE   PS   PB
    e=NB    NB   NB   NB   NB   NM
    e=NS    NB   NB   NM   NS   ZE
    e=ZE    NM   NS   ZE   PS   PM
    e=PS    NS   ZE   PS   PM   PB
    e=PB    ZE   PS   PM   PB   PB

Justification, row by row:
* NB (near/below 3.9): stop insulin unless glucose is already rising fast;
  hypoglycaemia is the dominant acute risk (Mauseth et al. 2013 lost 2/10
  subjects to it).
* NS (between 3.9 and the setpoint): reduce insulin, more strongly the faster
  glucose falls; only when rising fast return to basal.
* ZE (at target): act on the trend alone - anticipatory, like a derivative term.
* PS/PB (high): increase insulin, but when glucose is already falling fast give
  less, because subcutaneous insulin takes ~1 h to act (1/k_a = 55 min) and
  earlier insulin is still working ("insulin stacking"). This mirrors the
  caregiver-style reasoning described for MD-Logic (Atlas et al. 2010).
* The table is monotone: output never decreases when error or trend increases.

Inference: Mamdani, AND = min, aggregation = max, defuzzification = centroid
(scikit-fuzzy defaults; centroid gives a smooth control surface). Membership
functions: evenly spaced triangles with shoulder trapezoids at the ends. The
output universe extends to +/-1.33 so the centroid of the end terms reaches +/-1.

Because the rules and membership functions are fixed in normalised
coordinates, the control surface is computed once on a 41 x 41 grid (step 0.05, which contains every membership-function breakpoint) and
interpolated bilinearly at run time (tests check the interpolation against
direct inference). Only the three scaling factors (Ge, Gr, Gu) are tuned.

The output is a SIMULATED control signal, not an insulin dose recommendation.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import skfuzzy as fuzz
from scipy.interpolate import RegularGridInterpolator
from skfuzzy import control as ctrl

from .base_controller import Controller

HYPO_ANCHOR_MMOL_L = 3.9
INPUT_TERMS = ("NB", "NS", "ZE", "PS", "PB")
OUTPUT_TERMS = ("NB", "NM", "NS", "ZE", "PS", "PM", "PB")
RULE_TABLE: tuple[tuple[str, ...], ...] = (
    ("NB", "NB", "NB", "NB", "NM"),
    ("NB", "NB", "NM", "NS", "ZE"),
    ("NM", "NS", "ZE", "PS", "PM"),
    ("NS", "ZE", "PS", "PM", "PB"),
    ("ZE", "PS", "PM", "PB", "PB"),
)
GRID_POINTS = 41


def build_fuzzy_system() -> tuple[ctrl.ControlSystem, ctrl.Antecedent, ctrl.Antecedent, ctrl.Consequent]:
    """Construct the scikit-fuzzy control system in normalised coordinates."""
    u_in = np.linspace(-1.0, 1.0, 401)
    u_out = np.linspace(-4.0 / 3.0, 4.0 / 3.0, 801)
    err = ctrl.Antecedent(u_in, "error")
    rate = ctrl.Antecedent(u_in, "trend")
    out = ctrl.Consequent(u_out, "insulin", defuzzify_method="centroid")

    for var in (err, rate):
        var["NB"] = fuzz.trapmf(u_in, [-1.0, -1.0, -1.0, -0.5])
        var["NS"] = fuzz.trimf(u_in, [-1.0, -0.5, 0.0])
        var["ZE"] = fuzz.trimf(u_in, [-0.5, 0.0, 0.5])
        var["PS"] = fuzz.trimf(u_in, [0.0, 0.5, 1.0])
        var["PB"] = fuzz.trapmf(u_in, [0.5, 1.0, 1.0, 1.0])
    step = 1.0 / 3.0
    for i, term in enumerate(OUTPUT_TERMS):
        c = -1.0 + i * step
        out[term] = fuzz.trimf(u_out, [c - step, c, c + step])

    rules = [
        ctrl.Rule(err[e_term] & rate[r_term], out[RULE_TABLE[i][j]])
        for i, e_term in enumerate(INPUT_TERMS)
        for j, r_term in enumerate(INPUT_TERMS)
    ]
    return ctrl.ControlSystem(rules), err, rate, out


def direct_inference(e_n: float, r_n: float) -> float:
    """Run full Mamdani inference at one normalised point (slow; for verification)."""
    system = _system()
    sim = ctrl.ControlSystemSimulation(system)
    sim.input["error"] = float(np.clip(e_n, -1, 1))
    sim.input["trend"] = float(np.clip(r_n, -1, 1))
    sim.compute()
    return float(np.clip(sim.output["insulin"], -1.0, 1.0))


@lru_cache(maxsize=1)
def _system() -> ctrl.ControlSystem:
    return build_fuzzy_system()[0]


@lru_cache(maxsize=1)
def control_surface() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(e_grid, r_grid, Y) with Y[i, j] = output at e_grid[i], r_grid[j]."""
    grid = np.linspace(-1.0, 1.0, GRID_POINTS)
    sim = ctrl.ControlSystemSimulation(_system())
    Y = np.empty((GRID_POINTS, GRID_POINTS))
    for i, e in enumerate(grid):
        for j, r in enumerate(grid):
            sim.input["error"] = e
            sim.input["trend"] = r
            sim.compute()
            Y[i, j] = sim.output["insulin"]
    return grid, grid.copy(), np.clip(Y, -1.0, 1.0)


@lru_cache(maxsize=1)
def _interpolator() -> RegularGridInterpolator:
    e, r, Y = control_surface()
    return RegularGridInterpolator((e, r), Y, method="linear")


class FuzzyController(Controller):
    """Mamdani fuzzy controller with tunable scaling factors Ge (mmol/L), Gr (mmol/L/min), Gu (U/h)."""

    name = "Fuzzy"

    def __init__(self, ge: float, gr: float, gu: float, use_lookup: bool = True):
        super().__init__()
        for label, v in (("ge", ge), ("gr", gr), ("gu", gu)):
            if not np.isfinite(v) or v <= 0:
                raise ValueError(f"{label} must be a finite positive number, got {v}")
        self.ge, self.gr, self.gu = float(ge), float(gr), float(gu)
        self.use_lookup = use_lookup
        self.last_output: float = 0.0

    def normalise(self, glucose: float, trend: float) -> tuple[float, float]:
        e = glucose - self.setpoint
        if e < 0:
            span = max(self.setpoint - HYPO_ANCHOR_MMOL_L, 1e-6)
            e_n = e / span
        else:
            e_n = e / self.ge
        return float(np.clip(e_n, -1, 1)), float(np.clip(trend / self.gr, -1, 1))

    def fuzzy_output(self, e_n: float, r_n: float) -> float:
        if self.use_lookup:
            return float(_interpolator()((e_n, r_n)))
        return direct_inference(e_n, r_n)

    def output_to_rate(self, y: float) -> float:
        return self.basal_u_per_h * (1.0 + y) if y < 0 else self.basal_u_per_h + y * self.gu

    def compute(self, t: float, glucose: float, trend: float, dt: float) -> float:
        y = self.fuzzy_output(*self.normalise(glucose, trend))
        self.last_output = y
        return self.output_to_rate(y)
