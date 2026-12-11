"""Controllers (Phase 3-4).

Planned:
    base_controller   Common interface: reset(), step(cgm_mmol_l, t_min) -> insulin rate (U/h).
    pid_controller    PID with anti-windup, filtered derivative and output limits.
    fuzzy_controller  Mamdani fuzzy controller (scikit-fuzzy) on glucose and rate of change.

Both controllers are tuned with the same objective, optimiser and budget
(research/methodology.md section 3). Outputs are simulated control signals,
not insulin dose recommendations.
"""
