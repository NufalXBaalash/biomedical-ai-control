"""Experiment E2: Three unannounced meals.

Condition definitions live in :func:`biomedical_control.experiments.scenarios`; this module runs them.
"""

from .run_all import run_experiment


def run():
    """Run E2 for both tuned controllers and write its results."""
    return run_experiment("E2")


if __name__ == "__main__":
    run()
