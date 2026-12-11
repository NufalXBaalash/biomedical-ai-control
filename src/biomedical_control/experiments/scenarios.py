"""Definitions of experiments E1-E6 (research/methodology.md section 4).

Every condition is applied identically to both controllers. Values marked
[assumption] are research-simulation design choices.
"""

from __future__ import annotations

import numpy as np

from ..models.patient_profiles import sample_cohort, sensitivity_scaled_patient
from ..models.physiological_parameters import HovorkaParameters
from ..simulation.disturbances import (
    Meal,
    MealPlan,
    hours,
    intra_patient_oscillation,
    standard_test_day,
    step_sensitivity_change,
)
from ..simulation.environment import SimulationConfig
from ..simulation.sensor import CGMSensor, InsulinPump
from .common import SEEDS, Condition

#: Wilinska2010 virtual-population mean insulin-to-carbohydrate ratio: 1.7 U per 10 g.
POPULATION_ICR_U_PER_G = 0.17

COHORT_SEED = 2026
COHORT_SIZE = 30
SI_FACTORS = (0.5, 0.75, 1.0, 1.25, 1.5)


def e1_baseline() -> list[Condition]:
    """E1: start at a 10 mmol/L steady state (no meals); controller must bring glucose to 6.5 mmol/L. 12 h."""
    return [Condition("E1", "start_10mmol", meals=MealPlan(),
                      config=SimulationConfig(duration_min=hours(12), initial_glucose=10.0))]


def e2_meal() -> list[Condition]:
    """E2: 24 h, unannounced 50/70/80 g meals at 07:00/12:00/18:00, nominal patient."""
    return [Condition("E2", "three_unannounced_meals", meals=standard_test_day())]


def e3_meal_scenarios() -> list[Condition]:
    """E3: meal variants. 'announced_bolus' gives the SAME population-ICR bolus with each meal for both controllers."""
    std = standard_test_day()
    plans = {
        "small_meals": MealPlan((Meal(hours(7), 30), Meal(hours(12), 40), Meal(hours(18), 50))),
        "large_meals": MealPlan((Meal(hours(7), 80), Meal(hours(12), 100), Meal(hours(18), 110))),
        "late_snack": MealPlan(std.meals + (Meal(hours(22), 40),)),
        "skipped_lunch": MealPlan((Meal(hours(7), 50), Meal(hours(18), 80))),
    }
    conds = [Condition("E3", k, meals=v) for k, v in plans.items()]
    announced = MealPlan(tuple(Meal(m.time_min, m.grams, announced=True) for m in std.meals))
    conds.append(Condition("E3", "announced_bolus", meals=announced,
                           config=SimulationConfig(icr_u_per_g=POPULATION_ICR_U_PER_G)))
    # POST-HOC (added after the first results run): the population-mean ICR overdoses the nominal
    # patient even in open loop, so a 50 % bolus variant is added. Reported as exploratory.
    conds.append(Condition("E3", "announced_bolus_50pct_posthoc", meals=announced,
                           config=SimulationConfig(icr_u_per_g=0.5 * POPULATION_ICR_U_PER_G)))
    return conds


#: CGM noise levels (constant-CV generic model, Wilinska2010 used 2 %) [assumption: levels].
NOISE_LEVELS = {"cv2": (0.02, 0.0), "cv5": (0.05, 0.0), "cv10": (0.10, 0.0), "cv10_drop5": (0.10, 0.05)}


def e4_sensor_noise() -> list[Condition]:
    """E4: E2 meals with CGM noise; 30 paired seeds per level (stochastic)."""
    out = []
    for name, (cv, drop) in NOISE_LEVELS.items():
        out.append(Condition(
            "E4", name, meals=standard_test_day(), seeds=SEEDS, stochastic=True,
            sensor_factory=lambda s, cv=cv, drop=drop: CGMSensor(noise_cv=cv, dropout_prob=drop,
                                                                  rng=np.random.default_rng(s))))
    return out


def e5_patient_variability() -> list[Condition]:
    """E5: (a) insulin sensitivity x0.5-x1.5 (deterministic); (b) 30-patient cohort from Wilinska2010 Table 2 priors.

    Basal is the patient's own steady-state basal (correctly programmed pump), the
    controller gains are unchanged from tuning on the nominal patient.
    """
    out = [Condition("E5", f"SI_x{f:g}", params=sensitivity_scaled_patient(f).params,
                     meals=standard_test_day(), patient=f"SI_x{f:g}") for f in SI_FACTORS]
    for vp in sample_cohort(COHORT_SIZE, seed=COHORT_SEED):
        out.append(Condition("E5", "cohort", params=vp.params, meals=standard_test_day(), patient=vp.name))
    return out


def e6_unexpected() -> list[Condition]:
    """E6: disturbances the controller is not told about. All on the E2 meal day."""
    p = HovorkaParameters()
    day = standard_test_day()
    return [
        Condition("E6", "SI_drop_30pct_10h", params=step_sensitivity_change(p, hours(10), 0.7), meals=day),
        Condition("E6", "SI_rise_30pct_10h", params=step_sensitivity_change(p, hours(10), 1.3), meals=day),
        Condition("E6", "pump_50pct_12_16h", meals=day,
                  pump_factory=lambda s: InsulinPump(fault_windows=((hours(12), hours(16), 0.5),))),
        Condition("E6", "sensor_bias_plus15", meals=day,
                  sensor_factory=lambda s: CGMSensor(bias_factor=1.15, bias_from_min=hours(8))),
        Condition("E6", "sensor_bias_minus15", meals=day,
                  sensor_factory=lambda s: CGMSensor(bias_factor=0.85, bias_from_min=hours(8))),
        Condition("E6", "signal_loss_2h_12h30", meals=day,
                  sensor_factory=lambda s: CGMSensor(loss_windows=((hours(12.5), hours(14.5)),))),
        Condition("E6", "intra_patient_oscillation", meals=day, seeds=SEEDS, stochastic=True,
                  params_factory=lambda s: intra_patient_oscillation(p, np.random.default_rng(s))),
    ]


ALL_EXPERIMENTS = {
    "E1": e1_baseline, "E2": e2_meal, "E3": e3_meal_scenarios, "E4": e4_sensor_noise,
    "E5": e5_patient_variability, "E6": e6_unexpected,
}
