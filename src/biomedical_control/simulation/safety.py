"""Safety layer, identical for every controller.

The safety layer sits between the CGM and the controller (measurement checks)
and between the controller and the pump (command constraints). All thresholds
are RESEARCH-SIMULATION ASSUMPTIONS, chosen as follows:

* ``hypo_suspend_below`` = 3.9 mmol/L: the level-1 hypoglycaemia threshold
  (70 mg/dL) of the International Consensus on Time in Range (Battelino et al. 2019),
  reused here as a simulated low-glucose suspend rule.
* ``resume_above`` = 4.4 mmol/L: 0.5 mmol/L hysteresis to avoid on/off chatter
  around the threshold (engineering choice).
* ``max_rate_multiple_of_basal`` = 10: commanded insulin is capped at 10x the
  patient's basal rate (about 8.8 U/h for the nominal patient). Scaling the cap
  with basal keeps it proportionate across patients; the value is an assumption.
* ``max_hold_min`` = 15: a missing CGM sample is replaced by the last valid
  reading for up to 15 min (3 samples); after that the system falls back to the
  basal rate and does not run the controller on stale data.

This layer is part of the SIMULATED system. It does not make any controller
clinically safe.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class SafetyConfig:
    hypo_suspend_below: float = 3.9
    resume_above: float = 4.4
    max_rate_multiple_of_basal: float = 10.0
    max_hold_min: float = 15.0

    def __post_init__(self) -> None:
        if self.resume_above < self.hypo_suspend_below:
            raise ValueError("resume_above must be >= hypo_suspend_below")
        if self.max_rate_multiple_of_basal < 1 or self.max_hold_min < 0:
            raise ValueError("Invalid safety configuration")


@dataclass
class MeasurementDecision:
    glucose: float | None   #: value to give the controller, None -> fallback to basal
    held: bool              #: True if a stale value is being held
    fallback: bool          #: True if no usable value (controller bypassed)


@dataclass
class CommandDecision:
    rate_u_per_h: float
    suspended: bool
    clipped: bool


class SafetyLayer:
    """Stateful safety layer; call :meth:`reset` before each run."""

    def __init__(self, config: SafetyConfig | None = None):
        self.config = config or SafetyConfig()
        self.reset(basal_u_per_h=0.0)

    def reset(self, basal_u_per_h: float) -> None:
        self.basal = basal_u_per_h
        self.max_rate = self.config.max_rate_multiple_of_basal * basal_u_per_h
        self._last_valid: tuple[float, float] | None = None
        self._suspended = False

    def check_measurement(self, t: float, cgm: float) -> MeasurementDecision:
        """Validate a CGM reading. Invalid = NaN, infinite, or non-positive."""
        if cgm is not None and np.isfinite(cgm) and cgm > 0:
            self._last_valid = (t, float(cgm))
            return MeasurementDecision(float(cgm), held=False, fallback=False)
        if self._last_valid is not None and t - self._last_valid[0] <= self.config.max_hold_min + 1e-9:
            return MeasurementDecision(self._last_valid[1], held=True, fallback=False)
        return MeasurementDecision(None, held=False, fallback=True)

    def constrain(self, requested_u_per_h: float, glucose: float | None) -> CommandDecision:
        """Apply suspension and limits to a requested rate (U/h).

        With ``glucose=None`` (fallback) the basal rate is returned; suspension
        state is kept, so a pump suspended for low glucose stays suspended
        when the sensor drops out.
        """
        if glucose is not None:
            if glucose < self.config.hypo_suspend_below:
                self._suspended = True
            elif glucose >= self.config.resume_above:
                self._suspended = False
        if self._suspended:
            return CommandDecision(0.0, suspended=True, clipped=requested_u_per_h > 0)
        if glucose is None:
            return CommandDecision(self.basal, suspended=False, clipped=False)
        if not np.isfinite(requested_u_per_h):
            return CommandDecision(self.basal, suspended=False, clipped=True)
        rate = float(np.clip(requested_u_per_h, 0.0, self.max_rate))
        return CommandDecision(rate, suspended=False, clipped=rate != requested_u_per_h)
