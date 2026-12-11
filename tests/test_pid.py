"""Tests for the PID controller and the shared trend estimator."""

import numpy as np
import pytest

from biomedical_control.controllers.base_controller import TrendEstimator
from biomedical_control.controllers.pid_controller import PIDController
from biomedical_control.models.physiological_parameters import HovorkaParameters
from biomedical_control.simulation.disturbances import Meal, MealPlan
from biomedical_control.simulation.environment import SimulationConfig, simulate


def make(kp=1.0, ki=0.01, kd=10.0):
    c = PIDController(kp, ki, kd)
    c.reset(basal_u_per_h=1.0, setpoint=6.5)
    return c


def test_at_setpoint_and_flat_gives_basal():
    assert make().compute(0, 6.5, 0.0, 5) == pytest.approx(1.0)


def test_proportional_integral_derivative_terms():
    c = make(kp=0.5, ki=0.01, kd=20.0)
    u = c.compute(0, 8.5, 0.05, 5)  # e=2, integral=10, trend 0.05
    assert c.last_terms["P"] == pytest.approx(1.0)
    assert c.last_terms["I"] == pytest.approx(0.1)
    assert c.last_terms["D"] == pytest.approx(1.0)
    assert u == pytest.approx(3.1)


def test_output_increases_with_glucose_and_trend():
    assert make().compute(0, 9, 0, 5) > make().compute(0, 7, 0, 5)
    assert make().compute(0, 7, 0.1, 5) > make().compute(0, 7, -0.1, 5)


def test_anti_windup_undoes_integration_when_saturated_high():
    c = make(kp=0.0, ki=0.01, kd=0.0)
    for k in range(10):
        req = c.compute(k * 5, 12.0, 0.0, 5)
        c.notify_delivered(req, delivered=1.0, dt=5)  # limiter holds output at 1 U/h
    assert c.integral == pytest.approx(0.0)


def test_integration_continues_when_not_saturated():
    c = make(kp=0.0, ki=0.01, kd=0.0)
    for k in range(3):
        req = c.compute(k * 5, 8.5, 0.0, 5)
        c.notify_delivered(req, delivered=req, dt=5)
    assert c.integral == pytest.approx(30.0)


def test_integral_clamped():
    c = PIDController(0, 0.01, 0, integral_limit_u_per_h=2.0)
    c.reset(1.0, 6.5)
    for k in range(1000):
        c.compute(k * 5, 20.0, 0, 5)
    assert c.ki * c.integral == pytest.approx(2.0)
    for k in range(5000):
        c.compute(k * 5, 2.0, 0, 5)
    assert c.ki * c.integral == pytest.approx(-1.0)  # cannot cancel more than basal


def test_reset_clears_state():
    c = make()
    c.compute(0, 15, 0.1, 5)
    c.reset(1.0, 6.5)
    assert c.integral == 0.0


@pytest.mark.parametrize("bad", [-1.0, np.nan, np.inf])
def test_invalid_gains_rejected(bad):
    with pytest.raises(ValueError):
        PIDController(bad, 0, 0)


def test_trend_estimator_slope_and_missing_samples():
    est = TrendEstimator(window_min=20)
    for t in range(0, 30, 5):
        s = est.update(t, 5.0 + 0.1 * t)
    assert s == pytest.approx(0.1)
    s = est.update(30, np.nan)          # missing sample ignored
    assert s == pytest.approx(0.1)
    est.reset()
    assert est.update(0, 5.0) == 0.0     # one sample -> no trend


def test_pid_closed_loop_reduces_meal_peak_vs_open_loop():
    p = HovorkaParameters()
    meals = MealPlan((Meal(60, 70),))
    cfg = SimulationConfig(duration_min=12 * 60)
    ol = simulate(p, None, meals, cfg)
    cl = simulate(p, PIDController(0.5, 0.002, 30.0), meals, cfg)
    assert cl.plasma_glucose.max() < ol.plasma_glucose.max()
    # These hand-picked gains overdose after the meal; the safety layer must have suspended insulin.
    assert cl.suspended.any()
    assert np.all(cl.commanded[cl.suspended] == 0)


def test_closed_loop_is_reproducible():
    p = HovorkaParameters()
    a = simulate(p, PIDController(0.5, 0.002, 30.0), MealPlan((Meal(60, 50),)), SimulationConfig(duration_min=600))
    b = simulate(p, PIDController(0.5, 0.002, 30.0), MealPlan((Meal(60, 50),)), SimulationConfig(duration_min=600))
    assert np.array_equal(a.plasma_glucose, b.plasma_glucose)
