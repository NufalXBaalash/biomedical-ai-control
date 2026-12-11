"""Hovorka glucoregulatory model of type 1 diabetes.

Equations: Wilinska et al. (2010), Appendix A, with the two interpretations
documented in research/model_selection.md section 4:

1. insulin action uses one rate constant per effect,
   dx_i/dt = -kb_i * x_i + kb_i * S_i * I, so that x_i -> S_i * I at steady state;
2. endogenous glucose production is suppressed by insulin,
   EGP = max(0, EGP0 * (1 - x3)).

State vector (all per kg body weight where applicable)::

    index  name  units        meaning
    0      S1    mU/kg        insulin, accessible subcutaneous compartment
    1      S2    mU/kg        insulin, non-accessible subcutaneous compartment
    2      I     mU/L         plasma insulin concentration
    3      x1    1/min        remote insulin effect on glucose transport/distribution
    4      x2    1/min        remote insulin effect on glucose disposal
    5      x3    -            remote insulin effect on endogenous glucose production
    6      Q1    mmol/kg      glucose mass, accessible compartment
    7      Q2    mmol/kg      glucose mass, non-accessible compartment
    8      G1    mmol/kg      gut glucose, first compartment
    9      G2    mmol/kg      gut glucose, second compartment
    10     C     mmol/L       interstitial (subcutaneous) glucose concentration

Inputs: insulin infusion ``u`` in mU/kg/min and carbohydrate intake ``d`` in
mmol glucose/kg/min. Helpers convert from U/h and grams.

RESEARCH USE ONLY.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

from .physiological_parameters import MMOL_GLUCOSE_PER_GRAM, HovorkaParameters

STATE_NAMES: tuple[str, ...] = ("S1", "S2", "I", "x1", "x2", "x3", "Q1", "Q2", "G1", "G2", "C")
N_STATES: int = len(STATE_NAMES)
IDX = {name: i for i, name in enumerate(STATE_NAMES)}


def insulin_u_per_h_to_mu_per_kg_min(rate_u_per_h: float, body_weight: float) -> float:
    """Convert an insulin infusion rate from U/h (whole body) to mU/kg/min."""
    return rate_u_per_h * 1000.0 / 60.0 / body_weight


def insulin_mu_per_kg_min_to_u_per_h(rate: float, body_weight: float) -> float:
    """Convert an insulin infusion rate from mU/kg/min to U/h (whole body)."""
    return rate * body_weight * 60.0 / 1000.0


def carbs_g_per_min_to_mmol_per_kg_min(grams_per_min: float, body_weight: float) -> float:
    """Convert carbohydrate intake from g/min (whole body) to mmol glucose/kg/min."""
    return grams_per_min * MMOL_GLUCOSE_PER_GRAM / body_weight


def plasma_glucose(state: np.ndarray, p: HovorkaParameters) -> np.ndarray | float:
    """Plasma glucose G = Q1 / V_G (mmol/L). Works on a single state or an (11, n) array."""
    return state[IDX["Q1"]] / p.V_G


def gut_absorption_rate(G2: float, p: HovorkaParameters, ug_ceil: float | None = None) -> float:
    """Gut glucose appearance U_G (mmol/kg/min), optionally capped at ``ug_ceil``.

    Wilinska2010 implements the cap by lengthening t_max, which is equivalent
    to limiting U_G to ``ug_ceil`` while keeping G2 / t_max as the outflow.
    """
    ug = G2 / p.t_max
    if ug_ceil is not None and ug > ug_ceil:
        return ug_ceil
    return ug


def hovorka_rhs(t: float, x: np.ndarray, u: float, d: float, p: HovorkaParameters,
                ug_ceil: float | None = None) -> np.ndarray:
    """Right-hand side dx/dt of the Hovorka model.

    Parameters
    ----------
    t : float
        Time (min). Unused (the system is autonomous given u and d), kept for solve_ivp.
    x : ndarray, shape (11,)
        State vector, see module docstring.
    u : float
        Insulin infusion, mU/kg/min (>= 0).
    d : float
        Carbohydrate intake, mmol glucose/kg/min (>= 0), before bioavailability.
    p : HovorkaParameters
    ug_ceil : float or None
        Optional maximum gut absorption rate (mmol/kg/min).
    """
    S1, S2, I, x1, x2, x3, Q1, Q2, G1, G2, C = x
    G = Q1 / p.V_G
    # Guard the F01c / (V_G * G) term against G -> 0 (it tends to F01s / V_G / 1).
    G_safe = max(G, 1e-6)

    # Insulin absorption and kinetics
    dS1 = u - p.k_a * S1
    dS2 = p.k_a * S1 - p.k_a * S2
    dI = p.k_a * S2 / p.V_I - p.k_e * I

    # Insulin action
    dx1 = -p.kb1 * x1 + p.kb1 * p.S_IT * I
    dx2 = -p.kb2 * x2 + p.kb2 * p.S_ID * I
    dx3 = -p.kb3 * x3 + p.kb3 * p.S_IE * I

    # Gut absorption
    UG = gut_absorption_rate(G2, p, ug_ceil)
    dG1 = -G1 / p.t_max + p.bio * d
    dG2 = G1 / p.t_max - UG

    # Glucose kinetics
    F01c = (p.F01 / 0.85) * G_safe / (G_safe + 1.0)
    FR = p.R_cl * (G - p.R_thr) * p.V_G if G >= p.R_thr else 0.0
    EGP = max(0.0, p.EGP0 * (1.0 - x3))
    dQ1 = -(F01c / (p.V_G * G_safe) + x1) * Q1 + p.k12 * Q2 - FR + EGP + UG
    dQ2 = x1 * Q1 - (p.k12 + x2) * Q2

    # Interstitial glucose
    dC = p.k_a_int * (G - C)

    return np.array([dS1, dS2, dI, dx1, dx2, dx3, dQ1, dQ2, dG1, dG2, dC])


def _glucose_balance_residual(I: float, G: float, p: HovorkaParameters) -> float:
    """dQ1/dt at steady state as a function of plasma insulin I, for fixed glucose G."""
    x1, x2, x3 = p.S_IT * I, p.S_ID * I, p.S_IE * I
    Q1 = G * p.V_G
    Q2 = x1 * Q1 / (p.k12 + x2)
    F01c = (p.F01 / 0.85) * G / (G + 1.0)
    FR = p.R_cl * (G - p.R_thr) * p.V_G if G >= p.R_thr else 0.0
    EGP = max(0.0, p.EGP0 * (1.0 - x3))
    return -(F01c / (p.V_G * G) + x1) * Q1 + p.k12 * Q2 - FR + EGP


@dataclass(frozen=True)
class SteadyState:
    """Fasting steady state of the model at a given plasma glucose."""

    glucose: float           #: mmol/L
    insulin: float           #: plasma insulin, mU/L
    basal_mu_kg_min: float   #: insulin infusion holding the steady state, mU/kg/min
    basal_u_per_h: float     #: same, in U/h for the whole body
    state: np.ndarray        #: full 11-element state vector


def steady_state(glucose: float, p: HovorkaParameters) -> SteadyState:
    """Compute the fasting steady state that holds plasma glucose at ``glucose`` mmol/L.

    Solves dQ1/dt = 0 for plasma insulin with Brent's method, then back-computes
    all other states. Raises ``ValueError`` if no non-negative insulin level can
    hold this glucose (e.g. glucose so low that even zero insulin cannot keep it up).
    """
    if not np.isfinite(glucose) or glucose <= 0:
        raise ValueError(f"glucose must be a positive finite number, got {glucose}")
    f0 = _glucose_balance_residual(0.0, glucose, p)
    if f0 < 0:
        raise ValueError(
            f"Glucose {glucose} mmol/L cannot be held at steady state: it falls even with zero insulin."
        )
    hi = 10.0
    while _glucose_balance_residual(hi, glucose, p) > 0:
        hi *= 2
        if hi > 1e5:
            raise ValueError("No steady-state insulin found below 1e5 mU/L")
    I = brentq(_glucose_balance_residual, 0.0, hi, args=(glucose, p), xtol=1e-12)

    x1, x2, x3 = p.S_IT * I, p.S_ID * I, p.S_IE * I
    Q1 = glucose * p.V_G
    Q2 = x1 * Q1 / (p.k12 + x2)
    u_b = I * p.V_I * p.k_e
    S = u_b / p.k_a
    state = np.array([S, S, I, x1, x2, x3, Q1, Q2, 0.0, 0.0, glucose])
    return SteadyState(glucose, I, u_b, insulin_mu_per_kg_min_to_u_per_h(u_b, p.body_weight), state)


def carbs_grams_to_mmol_per_kg(grams: float, p: HovorkaParameters) -> float:
    """Total carbohydrate mass (g) to glucose amount per kg body weight (mmol/kg)."""
    return grams * MMOL_GLUCOSE_PER_GRAM / p.body_weight
