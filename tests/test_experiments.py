"""Tests for experiment execution, fairness and reproducibility."""

import json

import numpy as np
import pandas as pd
import pytest

from biomedical_control.evaluation.comparison import paired_tests, summarise
from biomedical_control.experiments import scenarios
from biomedical_control.experiments.common import SEEDS, Condition, run_condition, tuned_controllers
from biomedical_control.experiments.tuning import (
    DE_SETTINGS,
    FUZZY_BOUNDS,
    PID_BOUNDS,
    evaluate,
    make_fuzzy,
    make_pid,
    objective_from_result,
)
from biomedical_control.simulation.disturbances import standard_test_day, training_day
from biomedical_control.simulation.environment import SimulationConfig
from biomedical_control.simulation.sensor import CGMSensor


def test_all_experiments_define_conditions():
    for key, fn in scenarios.ALL_EXPERIMENTS.items():
        conds = fn()
        assert conds and all(c.experiment == key for c in conds)


def test_stochastic_conditions_use_fixed_seed_list():
    for fn in scenarios.ALL_EXPERIMENTS.values():
        for c in fn():
            if c.stochastic:
                assert c.seeds == SEEDS and len(SEEDS) == 30


def test_training_scenario_not_used_for_testing():
    train = training_day()
    for fn in scenarios.ALL_EXPERIMENTS.values():
        for c in fn():
            assert c.meals != train


def test_both_controllers_tuned_with_same_protocol():
    pid = tuned_controllers()  # loads JSON written by the tuning run
    assert set(pid) == {"PID", "Fuzzy"}
    from biomedical_control.experiments.common import RESULTS
    a = json.loads((RESULTS / "processed" / "tuning_pid.json").read_text())
    b = json.loads((RESULTS / "processed" / "tuning_fuzzy.json").read_text())
    assert a["settings"] == b["settings"] == {k: (list(v) if isinstance(v, tuple) else v)
                                              for k, v in DE_SETTINGS.items()}
    assert a["n_evaluations"] == b["n_evaluations"]
    assert len(PID_BOUNDS) == len(FUZZY_BOUNDS) == 3


def test_stored_tuning_objective_reproduces():
    from biomedical_control.experiments.common import RESULTS
    for name, factory in (("pid", make_pid), ("fuzzy", make_fuzzy)):
        d = json.loads((RESULTS / "processed" / f"tuning_{name}.json").read_text())
        assert evaluate(factory, list(d["best"].values())) == pytest.approx(d["objective"], rel=1e-9)


def test_stochastic_condition_paired_and_reproducible():
    cond = Condition("T", "noise", meals=standard_test_day(), seeds=(1, 2), stochastic=True,
                     config=SimulationConfig(duration_min=8 * 60),
                     sensor_factory=lambda s: CGMSensor(noise_cv=0.1, rng=np.random.default_rng(s)))
    ctrls = tuned_controllers()
    rows1, series1, res1 = run_condition(cond, ctrls)
    rows2, _, _ = run_condition(cond, ctrls)
    assert pd.DataFrame(rows1).equals(pd.DataFrame(rows2))
    # Same seed -> identical CGM noise sequence seen by both controllers at t=0..first sample
    assert res1[("PID", 1)].cgm[0] == res1[("Fuzzy", 1)].cgm[0]
    assert res1[("PID", 1)].cgm[0] != res1[("PID", 2)].cgm[0]


def test_summary_and_paired_tests_shapes():
    rows = []
    for s in range(8):
        for c in ("PID", "Fuzzy"):
            # Fuzzy = PID + 1 for every paired seed; seeds differ by 10 so pairing errors would show.
            rows.append({"experiment": "X", "condition": "c", "patient": "p", "controller": c, "seed": s,
                         **{m: 10.0 * s + (1 if c == "Fuzzy" else 0) for m in
                            ("tir", "tbr_total", "tbr2", "tar_total", "tar2", "rmse", "mae", "g_min", "g_max",
                             "control_mean_abs_change", "total_insulin_u", "suspension_min")}})
    df = pd.DataFrame(rows)
    s = summarise(df)
    assert len(s) == 2 and s["tir_count"].tolist() == [8, 8]
    t = paired_tests(df)
    tir = t[t.metric == "tir"].iloc[0]
    assert tir.n == 8 and tir.median_diff_fuzzy_minus_pid == pytest.approx(1.0)
    assert tir.fuzzy_better_fraction == 1.0


def test_objective_penalises_hypoglycaemia():
    class R:
        setpoint = 6.5
        plasma_glucose = np.full(10, 6.5)
    assert objective_from_result(R) == 0.0
    R.plasma_glucose = np.array([6.5] * 9 + [3.5])
    assert objective_from_result(R) == pytest.approx(0.9 + 2.0 * 10)
