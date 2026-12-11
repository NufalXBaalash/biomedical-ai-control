"""Metric tests against hand-computed values."""

import numpy as np
import pytest

from biomedical_control.evaluation import metrics as m


def test_mae_rmse():
    g = [5.5, 6.5, 8.5]
    assert m.mae(g, 6.5) == pytest.approx(1.0)
    assert m.rmse(g, 6.5) == pytest.approx(np.sqrt(5 / 3))


def test_ranges_partition_100_percent():
    g = [2.5, 3.0, 3.5, 3.9, 7.0, 10.0, 10.5, 13.9, 14.0, 20.0]
    tbr1, tbr2 = m.time_below_range(g)
    tar1, tar2 = m.time_above_range(g)
    tir = m.time_in_range(g)
    assert (tbr2, tbr1, tir, tar1, tar2) == pytest.approx((10, 20, 30, 20, 20))
    assert tbr1 + tbr2 + tir + tar1 + tar2 == pytest.approx(100)


def test_settling_time():
    t = np.arange(0, 50, 5.0)
    g = [10, 9, 8, 7.2, 6.9, 6.6, 6.4, 6.5, 6.5, 6.5]
    assert m.settling_time(t, g, 6.5, 0.5) == pytest.approx(20.0)
    assert m.settling_time(t, [6.5] * 10, 6.5) == 0.0
    assert np.isnan(m.settling_time(t, [6.5] * 9 + [9.0], 6.5))


def test_control_variability():
    mean_change, sd = m.control_variability([1, 2, 1, 2])
    assert mean_change == pytest.approx(1.0)
    assert sd == pytest.approx(0.5)


def test_invalid_input_rejected():
    with pytest.raises(ValueError):
        m.mae([], 6.5)
    with pytest.raises(ValueError):
        m.time_in_range([5.0, np.nan])
