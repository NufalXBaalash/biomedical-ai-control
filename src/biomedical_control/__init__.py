"""biomedical_control — research simulation of closed-loop blood glucose control.

Compares a classical PID controller with a Mamdani fuzzy logic controller on the
Hovorka type 1 diabetes model (parameters from Wilinska et al., 2010).

RESEARCH USE ONLY. Nothing in this package is a clinically validated insulin
dosing method. Do not use it to recommend insulin doses, treat patients, or
control real insulin pumps.

Subpackages
-----------
models        Glucose-insulin model, parameters and virtual patient profiles.
controllers   PID and fuzzy logic controllers sharing one interface.
simulation    Closed-loop environment, CGM sensor, disturbances, safety layer.
experiments   Reproducible experiments E1-E6.
evaluation    Metric definitions and controller comparison.
visualization Plotting helpers.
"""

__version__ = "0.1.0"
