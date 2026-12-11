"""Glucose-insulin model (Hovorka model, Wilinska et al. 2010 parameterisation).

Implemented:
    physiological_parameters  Nominal parameters, units, sources, validation (Phase 1).

Planned (Phase 2):
    glucose_model     11-state ODE right-hand side, steady-state solver.
    patient_profiles  Virtual patients: nominal, sensitivity-scaled, sampled from priors.

See research/model_selection.md for equations and the justification of each value.
"""

from .physiological_parameters import (
    GLUCOSE_MG_DL_PER_MMOL_L,
    MMOL_GLUCOSE_PER_GRAM,
    PARAMETER_SOURCES,
    HovorkaParameters,
)

__all__ = [
    "GLUCOSE_MG_DL_PER_MMOL_L",
    "MMOL_GLUCOSE_PER_GRAM",
    "PARAMETER_SOURCES",
    "HovorkaParameters",
]
