"""Continuous glucose monitor (CGM) and insulin pump models.

CGM: reads interstitial glucose C. Error model follows the *generic* model of
Wilinska et al. (2010): zero-mean, uncorrelated noise with constant coefficient
of variation. Added for robustness experiments (all assumptions):

* multiplicative bias (sensor calibration error),
* random dropouts (missing samples, returned as NaN),
* forced signal loss windows,
* reporting range 2.2-22.2 mmol/L (40-400 mg/dL, a typical CGM display range):
  values outside are clipped.

Pump: delivers the commanded rate times a delivery factor (1 = perfect),
optionally with constant-CV error (Wilinska2010 used 5 %).

RESEARCH USE ONLY.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

CGM_MIN_MMOL_L = 2.2
CGM_MAX_MMOL_L = 22.2


@dataclass
class CGMSensor:
    """CGM sensor model. All randomness comes from ``rng``."""

    noise_cv: float = 0.0
    bias_factor: float = 1.0
    dropout_prob: float = 0.0
    loss_windows: tuple[tuple[float, float], ...] = ()
    bias_from_min: float = 0.0
    rng: np.random.Generator = field(default_factory=lambda: np.random.default_rng(0))

    def __post_init__(self) -> None:
        if self.noise_cv < 0 or not 0 <= self.dropout_prob < 1 or self.bias_factor <= 0:
            raise ValueError("Invalid CGM sensor settings")

    def read(self, interstitial_glucose: float, t: float) -> float:
        """Return a CGM reading (mmol/L) or NaN if the sample is missing."""
        # Draw random numbers unconditionally so the random stream does not depend on state.
        noise = self.rng.normal(0.0, 1.0)
        drop = self.rng.uniform()
        if any(a <= t < b for a, b in self.loss_windows) or drop < self.dropout_prob:
            return float("nan")
        value = interstitial_glucose * (self.bias_factor if t >= self.bias_from_min else 1.0)
        value *= 1.0 + self.noise_cv * noise
        return float(np.clip(value, CGM_MIN_MMOL_L, CGM_MAX_MMOL_L))


@dataclass
class InsulinPump:
    """Pump: delivered = commanded * delivery_factor(t) * (1 + cv * noise), never negative."""

    error_cv: float = 0.0
    fault_windows: tuple[tuple[float, float, float], ...] = ()  # (start, end, delivery factor)
    rng: np.random.Generator = field(default_factory=lambda: np.random.default_rng(0))

    def deliver(self, commanded_u_per_h: float, t: float) -> float:
        noise = self.rng.normal(0.0, 1.0)
        factor = 1.0
        for a, b, f in self.fault_windows:
            if a <= t < b:
                factor = f
        return max(0.0, commanded_u_per_h * factor * (1.0 + self.error_cv * noise))
