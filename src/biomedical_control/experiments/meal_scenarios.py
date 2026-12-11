"""Experiment E3: Meal size/timing variants and identical meal bolus.

Condition definitions live in :func:`biomedical_control.experiments.scenarios`; this module runs them.
"""

from .run_all import run_experiment


def run():
    """Run E3 for both tuned controllers and write its results."""
    return run_experiment("E3")


if __name__ == "__main__":
    run()
