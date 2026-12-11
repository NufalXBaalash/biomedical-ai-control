"""Disturbances: meals and time-varying physiology.

Meals are carbohydrate amounts eaten at a constant rate over an eating period
(default 15 min, an assumption). Physiological disturbances are expressed as a
*parameter schedule*: a function ``t -> HovorkaParameters`` evaluated at the
start of every control interval, which covers sudden insulin-sensitivity
changes and the 5 %, 3 h sinusoidal intra-patient variability of Wilinska et al. (2010).

RESEARCH USE ONLY.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from ..models.physiological_parameters import HovorkaParameters

ParamSchedule = Callable[[float], HovorkaParameters]


@dataclass(frozen=True)
class Meal:
    """A meal: ``grams`` of carbohydrate starting at ``time_min``, eaten over ``duration_min``.

    ``announced`` meals trigger a feed-forward bolus in the closed loop
    (used only in the E3 bolus variant, identically for both controllers).
    """

    time_min: float
    grams: float
    duration_min: float = 15.0
    announced: bool = False

    def __post_init__(self) -> None:
        if self.grams < 0 or self.duration_min <= 0 or self.time_min < 0:
            raise ValueError(f"Invalid meal {self}")


@dataclass(frozen=True)
class MealPlan:
    meals: tuple[Meal, ...] = field(default_factory=tuple)

    def carb_rate_g_per_min(self, t0: float, t1: float) -> float:
        """Average carbohydrate intake rate (g/min) over [t0, t1).

        Averaging over the control interval keeps the input piecewise constant,
        so the ODE solver never steps across an input discontinuity.
        """
        if t1 <= t0:
            return 0.0
        total = 0.0
        for m in self.meals:
            overlap = max(0.0, min(t1, m.time_min + m.duration_min) - max(t0, m.time_min))
            total += m.grams * overlap / m.duration_min
        return total / (t1 - t0)

    def announced_in(self, t0: float, t1: float) -> list[Meal]:
        """Announced meals whose start time is in [t0, t1)."""
        return [m for m in self.meals if m.announced and t0 <= m.time_min < t1]

    def total_grams(self) -> float:
        return sum(m.grams for m in self.meals)


def hours(h: float) -> float:
    """Convenience: hours to minutes."""
    return h * 60.0


def constant_schedule(p: HovorkaParameters) -> ParamSchedule:
    return lambda t: p


def step_sensitivity_change(p: HovorkaParameters, at_min: float, factor: float) -> ParamSchedule:
    """Insulin sensitivities multiplied by ``factor`` from ``at_min`` onwards (unannounced to the controller)."""
    changed = p.scaled_insulin_sensitivity(factor)
    return lambda t: changed if t >= at_min else p


OSCILLATING_PARAMETERS = ("F01", "EGP0", "k12", "S_IT", "S_ID", "S_IE", "kb1", "kb2", "kb3", "k_e", "k_a_int")
"""Parameters marked 'oscillatory' in Wilinska2010 Tables 1-2."""


def intra_patient_oscillation(p: HovorkaParameters, rng: np.random.Generator,
                              amplitude: float = 0.05, period_min: float = 180.0) -> ParamSchedule:
    """Wilinska2010 intra-subject variability: each 'oscillatory' parameter is multiplied by
    ``1 + amplitude * sin(2*pi*t/period + phase)`` with its own phase drawn from U[0, period)."""
    phases = {name: rng.uniform(0.0, 2.0 * math.pi) for name in OSCILLATING_PARAMETERS}

    def schedule(t: float) -> HovorkaParameters:
        return p.with_changes(**{
            name: getattr(p, name) * (1.0 + amplitude * math.sin(2.0 * math.pi * t / period_min + ph))
            for name, ph in phases.items()
        })
    return schedule


def standard_test_day(start_h: float = 0.0) -> MealPlan:
    """Test-day meals (E2): 50 g breakfast 07:00, 70 g lunch 12:00, 80 g dinner 18:00.

    Times are hours after simulation start + ``start_h`` (simulation starts at 00:00).
    Meal sizes are an assumption (a typical three-meal day, 200 g CHO).
    """
    return MealPlan((Meal(hours(7 + start_h), 50), Meal(hours(12 + start_h), 70), Meal(hours(18 + start_h), 80)))


def training_day() -> MealPlan:
    """Tuning scenario, deliberately different from every test scenario: 40 g 06:30, 60 g 11:30, 75 g 17:30, 20 g 21:00."""
    return MealPlan((Meal(hours(6.5), 40), Meal(hours(11.5), 60), Meal(hours(17.5), 75), Meal(hours(21), 20)))
