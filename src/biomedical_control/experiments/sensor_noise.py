"""Experiment E4: CGM noise and dropouts (30 paired seeds).

Condition definitions live in :func:`biomedical_control.experiments.scenarios`; this module runs them.
"""

from .run_all import run_experiment


def run():
    """Run E4 for both tuned controllers and write its results."""
    return run_experiment("E4")


if __name__ == "__main__":
    run()
