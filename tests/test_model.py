"""Tests for the Hovorka model, patient profiles, disturbances, sensor and open-loop environment."""

import numpy as np
import pytest

from biomedical_control.models.glucose_model import (
    IDX,
    carbs_grams_to_mmol_per_kg,
    hovorka_rhs,
    insulin_mu_per_kg_min_to_u_per_h,
    insulin_u_per_h_to_mu_per_kg_min,
    steady_state,
)
from biomedical_control.models.patient_profiles import (
    nominal_patient,
    sample_cohort,
    sensitivity_scaled_patient,
)
from biomedical_control.models.physiological_parameters import HovorkaParameters
from biomedical_control.simulation.disturbances import (
    Meal,
    MealPlan,
    intra_patient_oscillation,
    step_sensitivity_change,
)
from biomedical_control.simulation.environment import SimulationConfig, simulate
from biomedical_control.simulation.sensor import CGMSensor, InsulinPump

P = HovorkaParameters()


@pytest.mark.parametrize("g", [4.5, 6.5, 8.0, 12.0])
def test_steady_state_has_zero_derivatives(g):
    ss = steady_state(g, P)
    dx = hovorka_rhs(0.0, ss.state, ss.basal_mu_kg_min, 0.0, P)
    assert np.max(np.abs(dx)) < 1e-12
    assert ss.state[IDX["C"]] == pytest.approx(g)


def test_steady_state_basal_matches_phase1_check():
    ss = steady_state(6.5, P)
    assert ss.basal_u_per_h == pytest.approx(0.876, abs=0.002)
    assert ss.insulin == pytest.approx(11.61, abs=0.01)


def test_higher_insulin_sensitivity_needs_less_basal():
    lo = steady_state(6.5, P.scaled_insulin_sensitivity(1.5)).basal_u_per_h
    hi = steady_state(6.5, P.scaled_insulin_sensitivity(0.5)).basal_u_per_h
    assert lo < steady_state(6.5, P).basal_u_per_h < hi


def test_steady_state_rejects_invalid_glucose():
    with pytest.raises(ValueError):
        steady_state(-1.0, P)
    with pytest.raises(ValueError):
        steady_state(float("nan"), P)


def test_unit_conversions_round_trip():
    assert insulin_mu_per_kg_min_to_u_per_h(insulin_u_per_h_to_mu_per_kg_min(1.3, 70), 70) == pytest.approx(1.3)
    assert carbs_grams_to_mmol_per_kg(180.16, HovorkaParameters(body_weight=1.0)) == pytest.approx(1000.0)


def test_open_loop_basal_holds_glucose():
    r = simulate(P, None, config=SimulationConfig(duration_min=12 * 60))
    assert np.max(np.abs(r.plasma_glucose - 6.5)) < 1e-4


def test_zero_insulin_glucose_rises_monotonically():
    r = simulate(P, None, config=SimulationConfig(duration_min=10 * 60), open_loop_rate_u_per_h=0.0)
    assert np.all(np.diff(r.plasma_glucose) >= -1e-9)
    assert r.plasma_glucose[-1] > 10.0


def test_meal_raises_then_returns_and_states_nonnegative():
    r = simulate(P, None, MealPlan((Meal(60, 70),)), SimulationConfig(duration_min=24 * 60))
    G = r.plasma_glucose
    assert G.max() > 10.0
    assert 60 < r.t[np.argmax(G)] < 6 * 60
    assert abs(G[-1] - 6.5) < 0.5
    assert np.all(r.states >= 0)


def test_carbohydrate_mass_balance():
    """All ingested glucose x bioavailability passes through the gut compartments."""
    grams = 60.0
    r = simulate(P, None, MealPlan((Meal(0, grams),)), SimulationConfig(duration_min=12 * 60))
    ingested = carbs_grams_to_mmol_per_kg(grams, P) * P.bio
    dt = r.t[1] - r.t[0]
    # absorbed = integral of G2/t_max; approximate with trapezoid on 5-min grid + remainder in gut
    absorbed = np.trapezoid(r.states[:, IDX["G2"]] / P.t_max, dx=dt)
    remaining = r.states[-1, IDX["G1"]] + r.states[-1, IDX["G2"]]
    assert absorbed + remaining == pytest.approx(ingested, rel=0.02)


def test_interstitial_lags_plasma():
    r = simulate(P, None, MealPlan((Meal(60, 70),)), SimulationConfig(duration_min=8 * 60))
    assert r.t[np.argmax(r.interstitial)] > r.t[np.argmax(r.plasma_glucose)]


def test_solver_tolerance_insensitivity():
    meals = MealPlan((Meal(60, 70),))
    a = simulate(P, None, meals, SimulationConfig(duration_min=12 * 60, rtol=1e-6, atol=1e-9))
    b = simulate(P, None, meals, SimulationConfig(duration_min=12 * 60, rtol=1e-9, atol=1e-12, method="RK45"))
    assert np.max(np.abs(a.plasma_glucose - b.plasma_glucose)) < 1e-3


def test_cohort_sampling_reproducible_and_valid():
    a = sample_cohort(5, seed=7)
    b = sample_cohort(5, seed=7)
    assert [x.params for x in a] == [x.params for x in b]
    assert sample_cohort(5, seed=8)[0].params != a[0].params
    for vp in a:
        assert vp.params.R_cl >= 0
        assert 0.02 <= vp.params.k_a_int <= 0.5
        steady_state(6.5, vp.params)  # every sampled patient has a steady state


def test_cohort_table1_kept_at_means_by_default():
    for vp in sample_cohort(3, seed=1):
        assert vp.params.S_IT == P.S_IT and vp.params.EGP0 == P.EGP0


def test_patient_profiles():
    assert nominal_patient().params == P
    assert sensitivity_scaled_patient(0.5).params.S_ID == pytest.approx(P.S_ID * 0.5)


def test_meal_rate_integrates_to_meal_mass():
    plan = MealPlan((Meal(7, 50, duration_min=15),))
    total = sum(plan.carb_rate_g_per_min(t, t + 5) * 5 for t in range(0, 60, 5))
    assert total == pytest.approx(50.0)
    with pytest.raises(ValueError):
        Meal(0, -10)


def test_parameter_schedules():
    s = step_sensitivity_change(P, 100.0, 0.7)
    assert s(99).S_IT == P.S_IT and s(100).S_IT == pytest.approx(0.7 * P.S_IT)
    osc = intra_patient_oscillation(P, np.random.default_rng(0))
    vals = [osc(t).EGP0 / P.EGP0 for t in np.arange(0, 180, 5)]
    assert max(vals) <= 1.05 + 1e-12 and min(vals) >= 0.95 - 1e-12 and max(vals) - min(vals) > 0.05


def test_cgm_sensor_noise_and_dropouts_reproducible():
    s1 = CGMSensor(noise_cv=0.1, dropout_prob=0.2, rng=np.random.default_rng(3))
    s2 = CGMSensor(noise_cv=0.1, dropout_prob=0.2, rng=np.random.default_rng(3))
    r1 = [s1.read(7.0, t) for t in range(0, 500, 5)]
    r2 = [s2.read(7.0, t) for t in range(0, 500, 5)]
    assert np.array_equal(r1, r2, equal_nan=True)
    assert np.isnan(r1).any()
    vals = np.array(r1)[~np.isnan(r1)]
    assert 6.5 < vals.mean() < 7.5 and vals.std() > 0.3


def test_cgm_clipping_bias_and_loss():
    s = CGMSensor(bias_factor=1.2, loss_windows=((10, 20),))
    assert s.read(30.0, 0) == 22.2
    assert s.read(1.0, 0) == 2.2
    assert s.read(5.0, 0) == pytest.approx(6.0)
    assert np.isnan(s.read(5.0, 15))


def test_pump_fault_and_nonnegative():
    p = InsulinPump(fault_windows=((0, 60, 0.5),))
    assert p.deliver(2.0, 30) == pytest.approx(1.0)
    assert p.deliver(2.0, 90) == pytest.approx(2.0)
    assert InsulinPump(error_cv=5.0, rng=np.random.default_rng(1)).deliver(1.0, 0) >= 0.0
