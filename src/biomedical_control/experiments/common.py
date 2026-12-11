"""Shared experiment infrastructure.

* :func:`tuned_controllers` loads the tuned parameters written by the tuning
  harness and returns fresh-controller factories (a new controller per run).
* :func:`run_condition` runs one scenario for every controller and returns one
  metrics row per run, plus the long-format time series.
* Stochastic experiments use the fixed seed list :data:`SEEDS`; the same seed
  is used for both controllers, so comparisons are paired.

RESEARCH USE ONLY.
"""

from __future__ import annotations

import json
import platform
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from ..controllers.base_controller import Controller
from ..evaluation.metrics import compute_metrics
from ..models.physiological_parameters import HovorkaParameters
from ..simulation.disturbances import MealPlan, ParamSchedule
from ..simulation.environment import SimulationConfig, SimulationResult, simulate
from ..simulation.sensor import CGMSensor, InsulinPump
from .tuning import make_fuzzy, make_pid

PROJECT_ROOT = Path(__file__).resolve().parents[3]
RESULTS = PROJECT_ROOT / "results"
SEEDS: tuple[int, ...] = tuple(range(1000, 1030))  # 30 fixed seeds

ControllerFactory = Callable[[], Controller]


def tuned_controllers(processed_dir: Path | None = None) -> dict[str, ControllerFactory]:
    d = processed_dir or RESULTS / "processed"
    pid = json.loads((d / "tuning_pid.json").read_text())["best"]
    fz = json.loads((d / "tuning_fuzzy.json").read_text())["best"]
    return {
        "PID": lambda: make_pid([pid["kp"], pid["ki"], pid["kd"]]),
        "Fuzzy": lambda: make_fuzzy([fz["ge"], fz["gr"], fz["gu"]]),
    }


@dataclass
class Condition:
    """One experimental condition. ``sensor_factory``/``pump_factory`` receive a seed."""

    experiment: str
    condition: str
    params: HovorkaParameters | ParamSchedule = field(default_factory=HovorkaParameters)
    #: Optional per-seed parameter factory (overrides ``params``), e.g. random intra-patient oscillation.
    params_factory: Callable[[int], HovorkaParameters | ParamSchedule] | None = None
    meals: MealPlan = field(default_factory=MealPlan)
    config: SimulationConfig = field(default_factory=SimulationConfig)
    sensor_factory: Callable[[int], CGMSensor] | None = None
    pump_factory: Callable[[int], InsulinPump] | None = None
    seeds: tuple[int, ...] = (0,)
    stochastic: bool = False
    patient: str = "nominal"
    eval_start_min: float = 0.0


def run_condition(cond: Condition, controllers: dict[str, ControllerFactory],
                  include_open_loop: bool = False) -> tuple[list[dict], list[pd.DataFrame], dict]:
    rows: list[dict] = []
    series: list[pd.DataFrame] = []
    results: dict[tuple[str, int], SimulationResult] = {}
    names = list(controllers) + (["Open loop"] if include_open_loop else [])
    for seed in cond.seeds:
        for name in names:
            params = cond.params_factory(seed) if cond.params_factory else cond.params
            sensor = cond.sensor_factory(seed) if cond.sensor_factory else None
            pump = cond.pump_factory(seed) if cond.pump_factory else None
            ctrl = controllers[name]() if name != "Open loop" else None
            r = simulate(params, ctrl, cond.meals, cond.config, sensor=sensor, pump=pump)
            m = compute_metrics(r, start_min=cond.eval_start_min)
            rows.append({"experiment": cond.experiment, "condition": cond.condition, "patient": cond.patient,
                         "controller": name, "seed": seed, "stochastic": cond.stochastic, **m.as_dict()})
            df = r.to_frame()
            df.insert(0, "seed", seed)
            df.insert(0, "controller", name)
            df.insert(0, "patient", cond.patient)
            df.insert(0, "condition", cond.condition)
            series.append(df)
            results[(name, seed)] = r
    return rows, series, results


def environment_info() -> dict:
    import matplotlib
    import scipy
    import skfuzzy

    return {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "pandas": pd.__version__, "matplotlib": matplotlib.__version__, "scikit-fuzzy": skfuzzy.__version__,
            "platform": platform.platform()}


def save_experiment(name: str, rows: list[dict], series: list[pd.DataFrame], config: dict,
                    results_dir: Path | None = None) -> pd.DataFrame:
    """Write raw time series, run config and per-run metrics for one experiment."""
    root = results_dir or RESULTS
    (root / "raw").mkdir(parents=True, exist_ok=True)
    (root / "processed").mkdir(parents=True, exist_ok=True)
    pd.concat(series, ignore_index=True).to_csv(root / "raw" / f"{name}_timeseries.csv.gz", index=False,
                                                float_format="%.6g")
    meta = {"experiment": name, "config": config, "environment": environment_info()}
    (root / "raw" / f"{name}_config.json").write_text(json.dumps(meta, indent=2, default=str))
    metrics = pd.DataFrame(rows)
    metrics.to_csv(root / "processed" / f"{name}_metrics.csv", index=False, float_format="%.6g")
    return metrics
