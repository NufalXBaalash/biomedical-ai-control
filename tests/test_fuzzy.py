"""Tests for the Mamdani fuzzy controller."""

import numpy as np
import pytest

from biomedical_control.controllers import fuzzy_controller as fc
from biomedical_control.controllers.fuzzy_controller import FuzzyController


def make(ge=5.0, gr=0.1, gu=6.0):
    c = FuzzyController(ge, gr, gu)
    c.reset(basal_u_per_h=1.0, setpoint=6.5)
    return c


def test_rule_table_is_complete_and_monotone():
    order = {t: i for i, t in enumerate(fc.OUTPUT_TERMS)}
    table = np.array([[order[x] for x in row] for row in fc.RULE_TABLE])
    assert table.shape == (5, 5)
    assert np.all(np.diff(table, axis=0) >= 0)  # more error -> never less insulin
    assert np.all(np.diff(table, axis=1) >= 0)  # faster rise -> never less insulin


def test_surface_is_zero_at_origin_and_saturates_at_corners():
    e, r, Y = fc.control_surface()
    assert Y[len(e) // 2, len(r) // 2] == pytest.approx(0.0, abs=1e-9)
    assert Y[0, 0] == pytest.approx(-1.0, abs=1e-6)
    assert Y[-1, -1] == pytest.approx(1.0, abs=1e-6)
    # Centroid defuzzification of a monotone Mamdani rule base is only approximately
    # monotone; dips up to 0.017 (of a [-1, 1] range) occur near term boundaries.
    assert np.diff(Y, axis=0).min() > -0.02 and np.diff(Y, axis=1).min() > -0.02


def test_lookup_matches_direct_inference():
    rng = np.random.default_rng(0)
    c = make()
    for e_n, r_n in rng.uniform(-1, 1, (40, 2)):
        assert abs(c.fuzzy_output(e_n, r_n) - fc.direct_inference(e_n, r_n)) < 0.03


def test_basal_at_setpoint_and_flat_trend():
    assert make().compute(0, 6.5, 0.0, 5) == pytest.approx(1.0, abs=1e-9)


def test_insulin_off_at_hypo_anchor_when_falling():
    assert make().compute(0, 3.9, -0.1, 5) == pytest.approx(0.0, abs=1e-6)


def test_asymmetric_normalisation_anchor():
    c = make(ge=5.0)
    assert c.normalise(3.9, 0)[0] == pytest.approx(-1.0)
    assert c.normalise(11.5, 0)[0] == pytest.approx(1.0)
    assert c.normalise(30.0, 10.0) == (1.0, 1.0)  # clipped


def test_output_bounded_and_monotone_in_glucose():
    c = make()
    rates = [c.compute(0, g, 0.0, 5) for g in np.linspace(2, 22, 41)]
    assert min(rates) >= 0.0 and max(rates) <= 1.0 + 6.0 + 1e-9
    assert np.all(np.diff(rates) >= -0.02 * 6.0)


def test_output_mapping():
    c = make(gu=4.0)
    assert c.output_to_rate(-1.0) == 0.0
    assert c.output_to_rate(-0.5) == pytest.approx(0.5)
    assert c.output_to_rate(0.5) == pytest.approx(3.0)


@pytest.mark.parametrize("bad", [0.0, -1.0, np.nan])
def test_invalid_scaling_rejected(bad):
    with pytest.raises(ValueError):
        FuzzyController(bad, 0.1, 1.0)
