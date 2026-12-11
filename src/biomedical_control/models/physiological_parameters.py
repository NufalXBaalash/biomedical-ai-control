"""Physiological parameters of the Hovorka type 1 diabetes model.

All nominal values come from Wilinska et al. (2010), J Diabetes Sci Technol
4(1):132-144, doi:10.1177/193229681000400117, Tables 1-2 and Appendix A.
Table 1 values are means of marginal lognormal distributions; Table 2 values
are the central values of the published priors (see research/model_selection.md
section 5.1 for how each was derived).

Units: glucose masses in mmol/kg, concentrations in mmol/L, insulin
concentration in mU/L, time in minutes. Per-kg quantities are scaled by body
weight only at the model's input/output boundary.

RESEARCH USE ONLY: these are population-average simulation parameters, not
values for any real person.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, fields, replace

#: Molar mass of glucose is 180.16 g/mol, so 1 g carbohydrate = 1000/180.16 mmol.
MMOL_GLUCOSE_PER_GRAM: float = 1000.0 / 180.16

#: 1 mmol/L glucose = 18.016 mg/dL (molar mass / 10).
GLUCOSE_MG_DL_PER_MMOL_L: float = 18.016

_W = "Wilinska2010"

#: Source, units and meaning of every parameter. Keys match HovorkaParameters fields.
PARAMETER_SOURCES: dict[str, dict[str, str]] = {
    "F01": {"units": "mmol/kg/min", "meaning": "Non-insulin-dependent glucose flux",
            "source": f"{_W} Table 1 (11.1 umol/kg/min)"},
    "EGP0": {"units": "mmol/kg/min", "meaning": "Endogenous glucose production at zero insulin",
             "source": f"{_W} Table 1 (16.9 umol/kg/min)"},
    "k12": {"units": "1/min", "meaning": "Transfer rate, non-accessible to accessible glucose compartment",
            "source": f"{_W} Table 1"},
    "S_IT": {"units": "1/min per mU/L", "meaning": "Insulin sensitivity of glucose transport/distribution",
             "source": f"{_W} Table 1"},
    "S_ID": {"units": "1/min per mU/L", "meaning": "Insulin sensitivity of glucose disposal",
             "source": f"{_W} Table 1"},
    "S_IE": {"units": "per mU/L", "meaning": "Insulin sensitivity of suppression of endogenous glucose production",
             "source": f"{_W} Table 1"},
    "kb1": {"units": "1/min", "meaning": "Rate constant of remote insulin effect x1", "source": f"{_W} Table 1"},
    "kb2": {"units": "1/min", "meaning": "Rate constant of remote insulin effect x2", "source": f"{_W} Table 1"},
    "kb3": {"units": "1/min", "meaning": "Rate constant of remote insulin effect x3", "source": f"{_W} Table 1"},
    "V_G": {"units": "L/kg", "meaning": "Glucose distribution volume",
            "source": f"{_W} Table 2, ln(V_G) ~ N(ln 0.15, 0.23^2); median"},
    "R_thr": {"units": "mmol/L", "meaning": "Renal glucose clearance threshold",
              "source": f"{_W} Table 2, N(9, 1.5^2); mean"},
    "R_cl": {"units": "1/min", "meaning": "Renal clearance rate",
             "source": f"{_W} Table 2, N(0.01, 0.025^2); mean"},
    "V_I": {"units": "L/kg", "meaning": "Insulin distribution volume",
            "source": f"{_W} Table 2, N(0.12, 0.012^2); mean"},
    "k_a": {"units": "1/min", "meaning": "Subcutaneous insulin absorption rate",
            "source": f"{_W} Table 2, N(0.018, 0.0045^2); mean"},
    "k_e": {"units": "1/min", "meaning": "Plasma insulin elimination rate",
            "source": f"{_W} Table 2, N(0.14, 0.035^2); mean"},
    "bio": {"units": "fraction", "meaning": "Carbohydrate bioavailability",
            "source": f"{_W} Table 2, U(70%, 120%); mean"},
    "t_max": {"units": "min", "meaning": "Time-to-maximum of carbohydrate absorption",
              "source": f"{_W} Table 2, ln(1/t_max) ~ N(-3.689, 0.25^2); median = 40 min"},
    "k_a_int": {"units": "1/min", "meaning": "Plasma-to-interstitial glucose transfer rate",
                "source": f"{_W} Table 2, ln(k_a_int) ~ N(-2.372, 1.092^2); median"},
    "body_weight": {"units": "kg", "meaning": "Body weight",
                    "source": f"{_W} virtual population mean (74.9 +/- 14.4 kg)"},
}


@dataclass(frozen=True)
class HovorkaParameters:
    """Parameters of one virtual patient in the Hovorka model.

    Defaults are the nominal (population-central) values documented in
    ``PARAMETER_SOURCES``. Instances are immutable; use :meth:`with_changes`
    to derive variants (e.g. scaled insulin sensitivity).
    """

    # Glucose kinetics and insulin action (Wilinska2010 Table 1)
    F01: float = 11.1e-3
    EGP0: float = 16.9e-3
    k12: float = 0.060
    S_IT: float = 18.41e-4
    S_ID: float = 5.05e-4
    S_IE: float = 0.019
    kb1: float = 0.0034
    kb2: float = 0.056
    kb3: float = 0.024
    # Sampled-prior parameters (Wilinska2010 Table 2), central values
    V_G: float = 0.15
    R_thr: float = 9.0
    R_cl: float = 0.01
    V_I: float = 0.12
    k_a: float = 0.018
    k_e: float = 0.14
    bio: float = 0.95
    t_max: float = 1.0 / math.exp(-3.689)  # = 40.0 min
    k_a_int: float = math.exp(-2.372)  # = 0.0933 1/min
    body_weight: float = 74.9

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        """Raise ``ValueError`` if any parameter is non-finite or physically invalid.

        Rates, volumes, sensitivities, ``t_max`` and body weight must be > 0.
        ``R_cl`` may be 0 (no renal clearance). ``bio`` must be in (0, 1.2],
        the upper bound of the published prior.
        """
        for f in fields(self):
            value = getattr(self, f.name)
            if not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{f.name} must be a finite number, got {value!r}")
        for name in ("F01", "EGP0", "k12", "S_IT", "S_ID", "S_IE", "kb1", "kb2", "kb3",
                     "V_G", "R_thr", "V_I", "k_a", "k_e", "t_max", "k_a_int", "body_weight"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be > 0, got {getattr(self, name)}")
        if self.R_cl < 0:
            raise ValueError(f"R_cl must be >= 0, got {self.R_cl}")
        if not 0 < self.bio <= 1.2:
            raise ValueError(f"bio must be in (0, 1.2], got {self.bio}")

    def with_changes(self, **changes: float) -> "HovorkaParameters":
        """Return a validated copy with some parameters replaced."""
        return replace(self, **changes)

    def scaled_insulin_sensitivity(self, factor: float) -> "HovorkaParameters":
        """Return a copy with S_IT, S_ID and S_IE all multiplied by ``factor``.

        Used for the patient-variability sensitivity analysis (experiment E5).
        """
        if factor <= 0 or not math.isfinite(factor):
            raise ValueError(f"factor must be a finite positive number, got {factor}")
        return replace(self, S_IT=self.S_IT * factor, S_ID=self.S_ID * factor, S_IE=self.S_IE * factor)

    def as_dict(self) -> dict[str, float]:
        """Parameters as a plain dict (for logging experiment configs)."""
        return asdict(self)
