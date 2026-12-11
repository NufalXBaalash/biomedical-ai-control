"""Tests for the Hovorka model parameter definitions (Phase 1)."""

import math

import pytest

from biomedical_control.models import (
    GLUCOSE_MG_DL_PER_MMOL_L,
    MMOL_GLUCOSE_PER_GRAM,
    PARAMETER_SOURCES,
    HovorkaParameters,
)


def test_nominal_values_match_wilinska_2010_tables():
    p = HovorkaParameters()
    # Table 1 (umol -> mmol conversion for F01 and EGP0)
    assert p.F01 == pytest.approx(0.0111)
    assert p.EGP0 == pytest.approx(0.0169)
    assert p.k12 == pytest.approx(0.060)
    assert p.S_IT == pytest.approx(18.41e-4)
    assert p.S_ID == pytest.approx(5.05e-4)
    assert p.S_IE == pytest.approx(0.019)
    assert (p.kb1, p.kb2, p.kb3) == pytest.approx((0.0034, 0.056, 0.024))
    # Table 2 central values
    assert p.V_G == pytest.approx(0.15)
    assert p.V_I == pytest.approx(0.12)
    assert p.k_a == pytest.approx(0.018)
    assert p.k_e == pytest.approx(0.14)
    assert p.R_thr == pytest.approx(9.0)
    assert p.R_cl == pytest.approx(0.01)


def test_derived_lognormal_medians():
    p = HovorkaParameters()
    assert p.t_max == pytest.approx(40.0, abs=0.01)  # 1 / exp(-3.689)
    assert p.k_a_int == pytest.approx(0.0933, abs=1e-4)  # exp(-2.372)


def test_every_parameter_has_a_documented_source():
    names = set(HovorkaParameters().as_dict())
    assert names == set(PARAMETER_SOURCES)
    for meta in PARAMETER_SOURCES.values():
        assert meta["units"] and meta["source"] and meta["meaning"]


@pytest.mark.parametrize("name", ["V_G", "k_a", "S_IT", "body_weight", "t_max"])
@pytest.mark.parametrize("bad", [0.0, -1.0, math.nan, math.inf])
def test_invalid_values_rejected(name, bad):
    with pytest.raises(ValueError):
        HovorkaParameters().with_changes(**{name: bad})


def test_bioavailability_bounds():
    HovorkaParameters(bio=1.2)  # upper bound of published prior is allowed
    with pytest.raises(ValueError):
        HovorkaParameters(bio=1.21)
    with pytest.raises(ValueError):
        HovorkaParameters(bio=0.0)


def test_renal_clearance_may_be_zero_but_not_negative():
    HovorkaParameters(R_cl=0.0)
    with pytest.raises(ValueError):
        HovorkaParameters(R_cl=-0.001)


def test_scaled_insulin_sensitivity_scales_only_sensitivities():
    p = HovorkaParameters()
    q = p.scaled_insulin_sensitivity(0.5)
    assert q.S_IT == pytest.approx(p.S_IT * 0.5)
    assert q.S_ID == pytest.approx(p.S_ID * 0.5)
    assert q.S_IE == pytest.approx(p.S_IE * 0.5)
    assert q.EGP0 == p.EGP0 and q.k_a == p.k_a
    with pytest.raises(ValueError):
        p.scaled_insulin_sensitivity(0)


def test_parameters_are_immutable():
    p = HovorkaParameters()
    with pytest.raises(AttributeError):
        p.V_G = 0.2  # type: ignore[misc]


def test_unit_conversion_constants():
    assert MMOL_GLUCOSE_PER_GRAM == pytest.approx(5.5506, abs=1e-3)
    assert 3.9 * GLUCOSE_MG_DL_PER_MMOL_L == pytest.approx(70.3, abs=0.1)
    assert 10.0 * GLUCOSE_MG_DL_PER_MMOL_L == pytest.approx(180.2, abs=0.1)
