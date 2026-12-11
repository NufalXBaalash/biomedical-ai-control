"""Virtual patient profiles.

Three kinds of virtual patient, all built from Wilinska et al. (2010):

* :func:`nominal_patient` - population central values (Tables 1-2).
* :func:`sensitivity_scaled_patient` - nominal patient with all three insulin
  sensitivities scaled by one factor (experiment E5, deterministic part).
* :func:`sample_cohort` - patients whose **Table 2** parameters are drawn from
  the published priors. Table 1 gives only means, so Table 1 parameters are
  kept at their means unless ``table1_cv`` is given; any non-zero
  ``table1_cv`` is an ILLUSTRATIVE assumption, not published data.

RESEARCH USE ONLY.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .physiological_parameters import HovorkaParameters

TABLE1_NAMES = ("F01", "EGP0", "k12", "S_IT", "S_ID", "S_IE", "kb1", "kb2", "kb3")


@dataclass(frozen=True)
class VirtualPatient:
    """A named parameter set."""

    name: str
    params: HovorkaParameters


def nominal_patient() -> VirtualPatient:
    """Population-central patient (research/model_selection.md section 5.1)."""
    return VirtualPatient("nominal", HovorkaParameters())


def sensitivity_scaled_patient(factor: float) -> VirtualPatient:
    """Nominal patient with S_IT, S_ID and S_IE multiplied by ``factor``."""
    return VirtualPatient(f"SI_x{factor:g}", HovorkaParameters().scaled_insulin_sensitivity(factor))


def _sample_one(rng: np.random.Generator, table1_cv: float) -> HovorkaParameters:
    """Draw one parameter set. Distributions follow Wilinska2010 Table 2 (N(mu, sigma^2) notation)."""
    def trunc_normal(mu: float, sd: float, lo: float) -> float:
        for _ in range(1000):
            v = rng.normal(mu, sd)
            if v > lo:
                return float(v)
        return float(mu)

    changes: dict[str, float] = {
        "V_G": float(math.exp(rng.normal(math.log(0.15), 0.23))),
        "R_thr": trunc_normal(9.0, 1.5, 0.0),
        # Published prior allows negative clearance; truncated at 0 (model_selection.md section 4).
        "R_cl": max(0.0, float(rng.normal(0.01, 0.025))),
        "V_I": trunc_normal(0.12, 0.012, 0.0),
        "k_a": trunc_normal(0.018, 0.0045, 0.0),
        "k_e": trunc_normal(0.14, 0.035, 0.0),
        "bio": float(rng.uniform(0.70, 1.20)),
        "t_max": float(1.0 / math.exp(rng.normal(-3.689, 0.25))),
        "k_a_int": float(math.exp(rng.normal(-2.372, 1.092))),
        "body_weight": trunc_normal(74.9, 14.4, 30.0),
    }
    if table1_cv > 0:
        nominal = HovorkaParameters()
        sigma = math.sqrt(math.log(1.0 + table1_cv**2))
        for name in TABLE1_NAMES:
            mean = getattr(nominal, name)
            changes[name] = float(mean * math.exp(rng.normal(-0.5 * sigma**2, sigma)))  # lognormal, mean preserved
    return HovorkaParameters().with_changes(**changes)


def sample_cohort(n: int, seed: int, table1_cv: float = 0.0, *,
                  k_a_int_bounds: tuple[float, float] = (0.02, 0.5)) -> list[VirtualPatient]:
    """Sample ``n`` virtual patients reproducibly.

    Parameters
    ----------
    n : int
        Number of patients.
    seed : int
        Seed for ``numpy.random.default_rng``.
    table1_cv : float
        Coefficient of variation applied (lognormally, mean-preserving) to the
        Table 1 parameters. 0 (default) keeps them at the published means.
        Any other value is an illustrative assumption.
    k_a_int_bounds : (float, float)
        Rejection bounds on the interstitial transfer rate. The published prior
        (log-SD 1.092) occasionally yields sensor lags of several hours or under
        two minutes; patients outside these bounds (time constants 2-50 min,
        an assumption) are redrawn.
    """
    if n < 1:
        raise ValueError("n must be >= 1")
    rng = np.random.default_rng(seed)
    out: list[VirtualPatient] = []
    while len(out) < n:
        p = _sample_one(rng, table1_cv)
        if not (k_a_int_bounds[0] <= p.k_a_int <= k_a_int_bounds[1]):
            continue
        out.append(VirtualPatient(f"cohort_{seed}_{len(out):03d}", p))
    return out
