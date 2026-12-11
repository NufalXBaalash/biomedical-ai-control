"""Experiment E6: Unannounced sensitivity, pump and sensor faults; intra-patient oscillation.

Condition definitions live in :func:`biomedical_control.experiments.scenarios`; this module runs them.
"""

from .run_all import run_experiment


def run():
    """Run E6 for both tuned controllers and write its results."""
    return run_experiment("E6")


if __name__ == "__main__":
    run()
