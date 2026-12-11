"""Tests for the shared safety layer, including in closed loop."""

import numpy as np
import pytest

from biomedical_control.controllers.base_controller import Controller
from biomedical_control.controllers.pid_controller import PIDController
from biomedical_control.models.physiological_parameters import HovorkaParameters
from biomedical_control.simulation.environment import SimulationConfig, simulate
from biomedical_control.simulation.safety import SafetyConfig, SafetyLayer
from biomedical_control.simulation.sensor import CGMSensor


def layer(basal=1.0):
    s = SafetyLayer()
    s.reset(basal)
    return s


def test_rate_clipped_to_zero_and_max():
    s = layer()
    assert s.constrain(-3.0, 7.0).rate_u_per_h == 0.0
    d = s.constrain(50.0, 7.0)
    assert d.rate_u_per_h == pytest.approx(10.0) and d.clipped


def test_suspension_with_hysteresis():
    s = layer()
    assert s.constrain(5.0, 3.8).suspended
    assert s.constrain(5.0, 4.2).suspended          # still below resume threshold
    d = s.constrain(5.0, 4.5)
    assert not d.suspended and d.rate_u_per_h == 5.0


def test_missing_measurement_held_then_fallback():
    s = layer()
    assert s.check_measurement(0, 7.0).glucose == 7.0
    m = s.check_measurement(10, np.nan)
    assert m.held and m.glucose == 7.0
    m = s.check_measurement(20, np.nan)
    assert m.fallback and m.glucose is None
    assert s.constrain(np.nan, None).rate_u_per_h == 1.0  # basal fallback


def test_invalid_values_treated_as_missing():
    s = layer()
    for bad in (np.nan, np.inf, -1.0, 0.0):
        assert s.check_measurement(0, bad).fallback


def test_suspension_persists_through_sensor_dropout():
    s = layer()
    s.constrain(1.0, 3.5)
    assert s.constrain(np.nan, None).rate_u_per_h == 0.0


def test_nonfinite_request_falls_back_to_basal():
    assert layer().constrain(np.inf, 7.0).rate_u_per_h == 1.0


def test_invalid_config_rejected():
    with pytest.raises(ValueError):
        SafetyConfig(hypo_suspend_below=4.0, resume_above=3.5)


class AlwaysMax(Controller):
    name = "always_max"

    def compute(self, t, glucose, trend, dt):
        return 1e6


def test_closed_loop_safety_prevents_runaway_and_suspends():
    r = simulate(HovorkaParameters(), AlwaysMax(), config=SimulationConfig(duration_min=24 * 60))
    assert np.nanmax(r.commanded) <= 10 * r.basal_u_per_h + 1e-9
    assert r.suspended.any()
    assert np.all(r.commanded[r.suspended] == 0)


def test_closed_loop_signal_loss_uses_basal():
    sensor = CGMSensor(loss_windows=((300, 420),))
    r = simulate(HovorkaParameters(), PIDController(0.5, 0.002, 30), config=SimulationConfig(duration_min=600),
                 sensor=sensor)
    fb = r.fallback
    assert fb.any()
    assert np.allclose(r.commanded[fb], r.basal_u_per_h)
    # last valid sample at 295 min is held up to 310 min; fallback starts at 315 min
    assert r.t[fb].min() == pytest.approx(315.0)
    assert r.t[fb].max() == pytest.approx(415.0)
