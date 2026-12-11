"""Experiment E5: Insulin-sensitivity scaling and sampled cohort.

Condition definitions live in :func:`biomedical_control.experiments.scenarios`; this module runs them.
"""

from .run_all import run_experiment


def run():
    """Run E5 for both tuned controllers and write its results."""
    return run_experiment("E5")


if __name__ == "__main__":
    run()
