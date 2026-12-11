"""Experiment E1: Baseline (start at 10 mmol/L, no meals).

Condition definitions live in :func:`biomedical_control.experiments.scenarios`; this module runs them.
"""

from .run_all import run_experiment


def run():
    """Run E1 for both tuned controllers and write its results."""
    return run_experiment("E1")


if __name__ == "__main__":
    run()
