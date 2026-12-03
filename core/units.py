import pint
from core.models import finite

ureg = pint.UnitRegistry()
ureg.define("lbmol = 453.59237 * mole")
STP_MOLAR_VOLUME = 359.0
PA_PER_CMHG = 101325 / 76
BARRER_TO_ENGLISH = 5.584e-12
PERMEABILITY_UNITS = ("English", "Pa-base", "Barrer")
LENGTH_UNITS = {"µm": "micrometer", "nm": "nanometer", "mm": "millimeter", "cm": "centimeter", "m": "meter", "in": "inch", "ft": "foot"}
PRESSURE_UNITS = {"psia": "psi", "Pa": "pascal", "kPa": "kilopascal", "bar(a)": "bar", "atm": "atmosphere"}
FLOW_UNITS = {"lbmol/h": "lbmol/hour", "mol/s": "mole/second", "kmol/h": "kilomole/hour", "ft³(STP)/min": None}


def convert_permeability(value, source_unit, target_unit="English"):
    value = finite(value, "Permeabilidad")
    if value <= 0:
        raise ValueError("La permeabilidad debe ser positiva.")
    factors = {"English": 1., "Barrer": BARRER_TO_ENGLISH, "Pa-base": PA_PER_CMHG * 1e10 * BARRER_TO_ENGLISH}
    if source_unit not in factors or target_unit not in factors:
        raise ValueError("Unidad de permeabilidad desconocida. GPU es permeancia, no permeabilidad.")
    return value * factors[source_unit] / factors[target_unit]


def _convert(value, source, target, units, positive=True):
    value = finite(value, "Valor")
    if value < 0 or (positive and value == 0):
        raise ValueError("La magnitud debe ser positiva.")
    if source not in units or target not in units:
        raise ValueError("Unidad desconocida; las presiones deben ser absolutas.")
    return (value * ureg(units[source])).to(units[target]).magnitude


def convert_length(value, source, target="ft"):
    return _convert(value, source, target, LENGTH_UNITS)


def convert_pressure(value, source, target="psia"):
    return _convert(value, source, target, PRESSURE_UNITS, False)


def convert_flow(value, source, target="lbmol/h"):
    if source == "ft³(STP)/min":
        value = finite(value, "Caudal") * 60 / STP_MOLAR_VOLUME
        source = "lbmol/h"
    if target == "ft³(STP)/min":
        return _convert(value, source, "lbmol/h", FLOW_UNITS) * STP_MOLAR_VOLUME / 60
    return _convert(value, source, target, FLOW_UNITS)
