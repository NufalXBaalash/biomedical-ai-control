"""Fair tuning harness used for BOTH controllers (research/methodology.md section 3).

Identical for both controllers:

* patient: nominal (Wilinska2010 central values);
* scenario: :func:`~biomedical_control.simulation.disturbances.training_day`
  (24 h, 4 unannounced meals; never reused as a test scenario), noise-free CGM,
  start at steady state 6.5 mmol/L;
* objective (fixed before tuning; weights are assumptions)::

      J = mean((G - G_sp)^2) + 2 * TBR_<3.9 [%] + 10 * TBR_<3.0 [%]

  i.e. squared tracking error in (mmol/L)^2 plus heavy penalties for time in
  hypoglycaemia (each % of time below 3.9 mmol/L costs as much as a 1.4 mmol/L RMS error);
* optimiser: ``scipy.optimize.differential_evolution`` with the same
  population size, iteration budget, seed and no gradient polishing;
* 3 tuned parameters each. Search bounds were set from unit reasoning before
  any tuning run (documented in the notebook) and are wide enough that no
  final parameter sits on a bound (checked in the results).
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from typing import Callable

import numpy as np
from scipy.optimize import differential_evolution

from ..controllers.base_controller import Controller
from ..controllers.fuzzy_controller import FuzzyController
from ..controllers.pid_controller import PIDController
from ..evaluation.metrics import rmse, time_below_range
from ..models.physiological_parameters import HovorkaParameters
from ..simulation.disturbances import training_day
from ..simulation.environment import SimulationConfig, simulate

TBR_WEIGHT = 2.0
TBR2_WEIGHT = 10.0

PID_BOUNDS = (("kp", 0.0, 4.0), ("ki", 0.0, 0.02), ("kd", 0.0, 120.0))
FUZZY_BOUNDS = (("ge", 1.0, 100.0), ("gr", 0.01, 0.3), ("gu", 0.5, 20.0))

DE_SETTINGS = dict(popsize=10, maxiter=25, seed=20261211, tol=0.0, atol=0.0, polish=False,
                   mutation=(0.5, 1.0), recombination=0.7, init="latinhypercube", updating="immediate")


def make_pid(x) -> PIDController:
    return PIDController(kp=x[0], ki=x[1], kd=x[2])


def make_fuzzy(x) -> FuzzyController:
    return FuzzyController(ge=x[0], gr=x[1], gu=x[2])


def objective_from_result(result) -> float:
    g = result.plasma_glucose
    tbr1, tbr2 = time_below_range(g)
    return float(rmse(g, result.setpoint) ** 2 + TBR_WEIGHT * (tbr1 + tbr2) + TBR2_WEIGHT * tbr2)


def evaluate(factory: Callable[[np.ndarray], Controller], x, params: HovorkaParameters | None = None) -> float:
    controller = factory(np.asarray(x, float))
    r = simulate(params or HovorkaParameters(), controller, training_day(), SimulationConfig())
    return objective_from_result(r)


@dataclass
class TuningResult:
    controller: str
    names: tuple[str, ...]
    best: dict
    objective: float
    n_evaluations: int
    seconds: float
    history: list[float]
    bounds: dict
    settings: dict
    on_bound: list[str]

    def to_json(self, path) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(asdict(self), f, indent=2)

    @classmethod
    def from_json(cls, path) -> "TuningResult":
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        d["names"] = tuple(d["names"])
        return cls(**d)


def tune(name: str, factory, bounds, settings: dict | None = None) -> TuningResult:
    """Tune one controller with differential evolution under the shared protocol."""
    settings = dict(DE_SETTINGS if settings is None else settings)
    names = tuple(b[0] for b in bounds)
    box = [(b[1], b[2]) for b in bounds]
    history: list[float] = []
    count = [0]

    def f(x):
        count[0] += 1
        return evaluate(factory, x)

    def cb(intermediate_result):
        history.append(float(intermediate_result.fun))

    t0 = time.time()
    res = differential_evolution(f, box, callback=cb, **settings)
    best = {n: float(v) for n, v in zip(names, res.x)}
    on_bound = [n for (n, lo, hi), v in zip(bounds, res.x) if min(v - lo, hi - v) <= 1e-3 * (hi - lo)]
    return TuningResult(name, names, best, float(res.fun), count[0], time.time() - t0, history,
                        {n: [lo, hi] for n, lo, hi in bounds}, settings, on_bound)
