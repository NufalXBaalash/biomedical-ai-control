"""Common controller interface and the shared glucose-trend estimator.

Both controllers receive exactly the same information at every sample:
time, the (safety-processed) CGM glucose, and the glucose trend computed by
:class:`TrendEstimator`. Giving both the same trend estimate keeps the
comparison fair: neither controller gets a better derivative signal.

Outputs are insulin infusion rates in U/h. They are SIMULATED control
signals, not dose recommendations.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque

import numpy as np


class TrendEstimator:
    """Glucose rate of change (mmol/L/min) by least-squares slope over a sliding window.

    Uses valid samples within the last ``window_min`` minutes (default 20 min,
    i.e. up to 5 CGM samples at 5-min sampling). A regression slope is less
    noise-sensitive than a two-point difference; it plays the role of the
    derivative filter recommended for PID under sensor noise (Marchetti et al. 2008).
    Returns 0 when fewer than two valid samples are available.
    """

    def __init__(self, window_min: float = 20.0):
        if window_min <= 0:
            raise ValueError("window_min must be > 0")
        self.window_min = window_min
        self._buf: deque[tuple[float, float]] = deque()

    def reset(self) -> None:
        self._buf.clear()

    def update(self, t: float, glucose: float) -> float:
        if np.isfinite(glucose):
            self._buf.append((t, glucose))
        while self._buf and self._buf[0][0] < t - self.window_min - 1e-9:
            self._buf.popleft()
        if len(self._buf) < 2:
            return 0.0
        ts = np.array([s[0] for s in self._buf])
        gs = np.array([s[1] for s in self._buf])
        ts = ts - ts.mean()
        denom = float(np.dot(ts, ts))
        return 0.0 if denom == 0 else float(np.dot(ts, gs - gs.mean()) / denom)


class Controller(ABC):
    """Base class for glucose controllers.

    Life cycle: ``reset(basal, setpoint)`` once per run, then ``compute`` every
    sample, followed by ``notify_delivered`` with what the safety layer actually
    allowed (used for anti-windup by controllers with internal state).
    """

    name: str = "controller"

    def __init__(self) -> None:
        self.basal_u_per_h: float = 0.0
        self.setpoint: float = 6.5

    def reset(self, basal_u_per_h: float, setpoint: float) -> None:
        if basal_u_per_h < 0 or not np.isfinite(basal_u_per_h):
            raise ValueError("basal must be a non-negative finite number")
        self.basal_u_per_h = basal_u_per_h
        self.setpoint = setpoint
        self._reset_state()

    def _reset_state(self) -> None:  # pragma: no cover - default no state
        pass

    @abstractmethod
    def compute(self, t: float, glucose: float, trend: float, dt: float) -> float:
        """Return requested insulin rate (U/h) given glucose (mmol/L) and trend (mmol/L/min)."""

    def notify_delivered(self, requested: float, delivered: float, dt: float) -> None:
        """Called after the safety layer; default does nothing."""
