"""Closed-loop simulation environment.

Sampled-data loop with zero-order hold: every ``dt`` minutes (default 5) the
CGM is read, the safety layer checks it, the controller computes a rate, the
safety layer constrains it, and the pump delivers it. Between samples the
Hovorka ODE is integrated with ``scipy.integrate.solve_ivp`` while insulin and
carbohydrate inputs are held constant.

The controller only ever sees CGM-derived values. Plasma glucose is recorded
for evaluation only.

RESEARCH USE ONLY.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp

from ..controllers.base_controller import Controller, TrendEstimator
from ..models.glucose_model import (
    N_STATES,
    carbs_g_per_min_to_mmol_per_kg_min,
    hovorka_rhs,
    insulin_u_per_h_to_mu_per_kg_min,
    steady_state,
)
from ..models.physiological_parameters import HovorkaParameters
from .disturbances import MealPlan, ParamSchedule, constant_schedule
from .safety import SafetyLayer
from .sensor import CGMSensor, InsulinPump


@dataclass
class SimulationConfig:
    duration_min: float = 24 * 60.0
    dt: float = 5.0                       #: control/sampling interval, min (assumption: typical CGM)
    setpoint: float = 6.5                 #: mmol/L (assumption, see methodology.md section 5)
    initial_glucose: float = 6.5          #: steady-state plasma glucose at t=0, mmol/L
    #: Insulin-to-carb ratio for announced meals (U per g). Wilinska2010 population mean is
    #: 1.7 U per 10 g; set per experiment. None disables boluses.
    icr_u_per_g: float | None = None
    ug_ceil: float | None = None          #: optional gut absorption cap, mmol/kg/min
    rtol: float = 1e-6
    atol: float = 1e-9
    method: str = "LSODA"

    def __post_init__(self) -> None:
        if self.dt <= 0 or self.duration_min < self.dt:
            raise ValueError("Need dt > 0 and duration >= dt")


@dataclass
class SimulationResult:
    t: np.ndarray                 #: sample times, min (length n)
    plasma_glucose: np.ndarray    #: mmol/L, true (evaluation only)
    interstitial: np.ndarray      #: mmol/L
    cgm: np.ndarray               #: raw CGM reading (NaN = missing)
    glucose_used: np.ndarray      #: value given to controller (NaN = fallback)
    trend: np.ndarray             #: mmol/L/min
    requested: np.ndarray         #: controller request, U/h (NaN when bypassed)
    commanded: np.ndarray         #: after safety layer, U/h
    delivered: np.ndarray         #: after pump, U/h (basal-type infusion)
    bolus_u: np.ndarray           #: meal bolus given at this sample, U
    carbs_g_per_min: np.ndarray
    suspended: np.ndarray
    fallback: np.ndarray
    states: np.ndarray            #: (n, 11)
    basal_u_per_h: float
    setpoint: float
    controller_name: str
    meta: dict = field(default_factory=dict)

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame({
            "t_min": self.t, "plasma_glucose": self.plasma_glucose, "interstitial": self.interstitial,
            "cgm": self.cgm, "glucose_used": self.glucose_used, "trend": self.trend,
            "requested_u_h": self.requested, "commanded_u_h": self.commanded,
            "delivered_u_h": self.delivered, "bolus_u": self.bolus_u,
            "carbs_g_min": self.carbs_g_per_min, "suspended": self.suspended, "fallback": self.fallback,
        })

    @property
    def total_insulin_u(self) -> float:
        dt = self.t[1] - self.t[0] if len(self.t) > 1 else 0.0
        return float(np.sum(self.delivered) * dt / 60.0 + np.sum(self.bolus_u))


def simulate(params: HovorkaParameters | ParamSchedule,
             controller: Controller | None,
             meals: MealPlan | None = None,
             config: SimulationConfig | None = None,
             sensor: CGMSensor | None = None,
             pump: InsulinPump | None = None,
             safety: SafetyLayer | None = None,
             open_loop_rate_u_per_h: float | None = None,
             initial_state: np.ndarray | None = None) -> SimulationResult:
    """Run one simulation.

    Parameters
    ----------
    params : HovorkaParameters or callable
        Patient parameters, or a schedule ``t -> HovorkaParameters`` for
        time-varying physiology. The basal rate and initial state are computed
        from the parameters at t = 0.
    controller : Controller or None
        None runs open loop at ``open_loop_rate_u_per_h`` (default: basal) with
        no safety layer.
    meals, config, sensor, pump, safety
        Defaults: no meals, :class:`SimulationConfig`, noise-free CGM,
        perfect pump, default :class:`SafetyLayer`.
    initial_state : ndarray or None
        Override the steady-state initial condition.
    """
    cfg = config or SimulationConfig()
    meals = meals or MealPlan()
    schedule = params if callable(params) else constant_schedule(params)
    sensor = sensor or CGMSensor()
    pump = pump or InsulinPump()
    p0 = schedule(0.0)
    bw = p0.body_weight

    ss = steady_state(cfg.initial_glucose, p0)
    # The basal rate is the patient's true steady-state basal at the setpoint
    # (assumes a correctly programmed pump basal; documented assumption).
    basal = steady_state(cfg.setpoint, p0).basal_u_per_h
    x = ss.state.copy() if initial_state is None else np.asarray(initial_state, float).copy()
    if x.shape != (N_STATES,):
        raise ValueError("initial_state must have 11 elements")

    closed_loop = controller is not None
    if closed_loop:
        safety = safety or SafetyLayer()
        safety.reset(basal)
        controller.reset(basal, cfg.setpoint)
    trend_est = TrendEstimator()
    ol_rate = basal if open_loop_rate_u_per_h is None else open_loop_rate_u_per_h
    if ol_rate < 0:
        raise ValueError("open-loop rate must be >= 0")

    n = int(round(cfg.duration_min / cfg.dt))
    rec = {k: np.full(n, np.nan) for k in ("t", "G", "C", "cgm", "gu", "trend", "req", "cmd", "dlv", "bolus", "carbs")}
    susp = np.zeros(n, bool)
    fb = np.zeros(n, bool)
    states = np.empty((n, N_STATES))

    for k in range(n):
        t = k * cfg.dt
        p = schedule(t)
        G_true = x[6] / p.V_G
        cgm = sensor.read(x[10], t)
        req = np.nan
        if closed_loop:
            m = safety.check_measurement(t, cgm)
            g_used = m.glucose if m.glucose is not None else np.nan
            trend = trend_est.update(t, cgm)  # trend only from real (not held) samples
            if m.fallback:
                decision = safety.constrain(np.nan, None)
            else:
                req = controller.compute(t, m.glucose, trend, cfg.dt)
                decision = safety.constrain(req, m.glucose)
            cmd = decision.rate_u_per_h
            if not m.fallback:
                controller.notify_delivered(req, cmd, cfg.dt)
            susp[k], fb[k] = decision.suspended, m.fallback
        else:
            g_used, trend, cmd = cgm, trend_est.update(t, cgm), ol_rate

        delivered = pump.deliver(cmd, t)
        bolus = 0.0
        if cfg.icr_u_per_g is not None and not susp[k]:
            bolus = sum(m_.grams for m_ in meals.announced_in(t, t + cfg.dt)) * cfg.icr_u_per_g
        carbs = meals.carb_rate_g_per_min(t, t + cfg.dt)

        u = insulin_u_per_h_to_mu_per_kg_min(delivered, bw) + bolus * 1000.0 / bw / cfg.dt
        d = carbs_g_per_min_to_mmol_per_kg_min(carbs, bw)

        rec["t"][k], rec["G"][k], rec["C"][k], rec["cgm"][k] = t, G_true, x[10], cgm
        rec["gu"][k], rec["trend"][k], rec["req"][k], rec["cmd"][k] = g_used, trend, req, cmd
        rec["dlv"][k], rec["bolus"][k], rec["carbs"][k] = delivered, bolus, carbs
        states[k] = x

        sol = solve_ivp(hovorka_rhs, (t, t + cfg.dt), x, method=cfg.method, args=(u, d, p, cfg.ug_ceil),
                        rtol=cfg.rtol, atol=cfg.atol)
        if not sol.success:
            raise RuntimeError(f"ODE integration failed at t={t}: {sol.message}")
        x = sol.y[:, -1]
        if np.any(x < -1e-6):
            raise RuntimeError(f"Negative state at t={t + cfg.dt}: {x}")
        x = np.maximum(x, 0.0)  # remove solver round-off below zero (|x| <= 1e-6)

    return SimulationResult(
        t=rec["t"], plasma_glucose=rec["G"], interstitial=rec["C"], cgm=rec["cgm"], glucose_used=rec["gu"],
        trend=rec["trend"], requested=rec["req"], commanded=rec["cmd"], delivered=rec["dlv"],
        bolus_u=rec["bolus"], carbs_g_per_min=rec["carbs"], suspended=susp, fallback=fb, states=states,
        basal_u_per_h=basal, setpoint=cfg.setpoint,
        controller_name=controller.name if closed_loop else "open_loop",
    )
