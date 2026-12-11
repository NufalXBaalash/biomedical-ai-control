"""PID glucose controller.

Control law (positional form, sampled every ``dt`` minutes)::

    e_k  = G_k - G_sp                       (mmol/L; positive -> glucose too high)
    I_k  = I_{k-1} + e_k * dt               (mmol/L * min)
    u_k  = u_basal + Kp * e_k + Ki * I_k + Kd * dG/dt_k     (U/h)

* The derivative acts on the measured glucose trend (not on the error), so a
  setpoint change does not cause a derivative kick. The trend comes from the
  shared least-squares :class:`~biomedical_control.controllers.base_controller.TrendEstimator`,
  which acts as the derivative filter (Marchetti et al. 2008 recommend filtering the
  derivative under sensor noise).
* Anti-windup by conditional integration: if the safety layer limited the
  output and the error would push further into that limit, the step's
  integral increment is undone. The integral term is also clamped to
  ``[-u_basal, integral_limit_u_per_h]``.
* Units: Kp in U/h per mmol/L; Ki in U/h per (mmol/L * min); Kd in U/h per (mmol/L/min).

The output is a SIMULATED control signal, not an insulin dose recommendation.
"""

from __future__ import annotations

import numpy as np

from .base_controller import Controller


class PIDController(Controller):
    name = "PID"

    def __init__(self, kp: float, ki: float, kd: float, integral_limit_u_per_h: float = 5.0):
        super().__init__()
        for label, v in (("kp", kp), ("ki", ki), ("kd", kd), ("integral_limit", integral_limit_u_per_h)):
            if not np.isfinite(v) or v < 0:
                raise ValueError(f"{label} must be a finite non-negative number, got {v}")
        self.kp, self.ki, self.kd = float(kp), float(ki), float(kd)
        self.integral_limit = float(integral_limit_u_per_h)
        self._reset_state()

    def _reset_state(self) -> None:
        self.integral = 0.0          # mmol/L * min
        self._last_increment = 0.0
        self._last_error = 0.0
        self.last_terms: dict[str, float] = {"P": 0.0, "I": 0.0, "D": 0.0}

    def _clamp_integral(self) -> None:
        if self.ki > 0:
            lo = -self.basal_u_per_h / self.ki
            hi = self.integral_limit / self.ki
            self.integral = float(np.clip(self.integral, lo, hi))

    def compute(self, t: float, glucose: float, trend: float, dt: float) -> float:
        e = glucose - self.setpoint
        before = self.integral
        self.integral += e * dt
        self._clamp_integral()
        self._last_increment = self.integral - before
        self._last_error = e
        P, I, D = self.kp * e, self.ki * self.integral, self.kd * trend
        self.last_terms = {"P": P, "I": I, "D": D}
        return self.basal_u_per_h + P + I + D

    def notify_delivered(self, requested: float, delivered: float, dt: float) -> None:
        """Conditional integration (anti-windup)."""
        tol = 1e-9
        limited_high = delivered < requested - tol and self._last_error > 0
        limited_low = delivered > requested + tol and self._last_error < 0
        if limited_high or limited_low:
            self.integral -= self._last_increment
            self._last_increment = 0.0
