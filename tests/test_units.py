import pytest
from core.units import convert_permeability, convert_length, convert_pressure, convert_flow


def test_permeability_roundtrip_and_ratio():
    a = convert_permeability(2.2e-13, "Pa-base", "Barrer")
    assert a == pytest.approx(2.933092105263158)
    internal = convert_permeability(a, "Barrer", "English")
    assert internal == pytest.approx(a * 5.584e-12)
    assert convert_permeability(internal, "English", "Pa-base") == pytest.approx(2.2e-13)
    assert internal / convert_permeability(.73e-13, "Pa-base", "English") == pytest.approx(2.2/.73)


def test_physical_units():
    assert convert_length(.2, "µm") == pytest.approx(6.561679790e-7)
    assert convert_pressure(1, "atm") == pytest.approx(14.6959488)
    assert convert_flow(20000, "ft³(STP)/min") == pytest.approx(3342.6183844)
    assert convert_flow(1, "mol/s") == pytest.approx(3600/453.59237)


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf")])
def test_invalid_units(value):
    with pytest.raises(ValueError):
        convert_permeability(value, "Barrer", "English")


def test_gauge_pressure_is_not_absolute():
    with pytest.raises(ValueError):
        convert_pressure(10, "psig")
