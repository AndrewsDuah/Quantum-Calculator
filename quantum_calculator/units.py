"""Unit tables and conversion.

Each dimension maps unit names to "how many SI base units is one of these".
Temperature is the odd one out (offsets), so it gets special handling.
The first unit listed for a dimension is the SI unit.
"""

import math

from . import constants as K

_eV = K.eV

UNITS = {
    "length": {
        "m": 1.0, "km": 1e3, "cm": 1e-2, "mm": 1e-3, "µm": 1e-6, "nm": 1e-9,
        "Å": 1e-10, "pm": 1e-12, "fm": 1e-15, "a₀": K.a0,
        "AU": K.AU, "ly": K.ly, "pc": K.pc, "in": 0.0254, "ft": 0.3048, "mi": 1609.344,
    },
    "area": {"m²": 1.0, "cm²": 1e-4, "mm²": 1e-6, "µm²": 1e-12, "barn": 1e-28},
    "volume": {"m³": 1.0, "L": 1e-3, "mL": 1e-6, "cm³": 1e-6, "mm³": 1e-9},
    "mass": {
        "kg": 1.0, "g": 1e-3, "mg": 1e-6, "u": K.u, "m_e": K.m_e, "m_p": K.m_p,
        "MeV/c²": 1e6 * _eV / K.c**2, "GeV/c²": 1e9 * _eV / K.c**2,
        "M_earth": K.M_earth, "M_sun": K.M_sun, "lb": 0.45359237,
    },
    "time": {
        "s": 1.0, "ms": 1e-3, "µs": 1e-6, "ns": 1e-9, "ps": 1e-12, "fs": 1e-15,
        "min": 60.0, "h": 3600.0, "day": 86400.0, "yr": 365.25 * 86400.0,
    },
    "speed": {"m/s": 1.0, "km/s": 1e3, "km/h": 1 / 3.6, "mph": 0.44704, "c": K.c},
    "acceleration": {"m/s²": 1.0, "g": K.g_n, "cm/s²": 1e-2},
    "energy": {
        "J": 1.0, "eV": _eV, "meV": 1e-3 * _eV, "keV": 1e3 * _eV, "MeV": 1e6 * _eV,
        "GeV": 1e9 * _eV, "kJ": 1e3, "cal": 4.184, "kcal": 4184.0, "kWh": 3.6e6,
        "erg": 1e-7, "Hartree": K.E_h, "Ry": K.E_h / 2,
        "cm⁻¹": K.h * K.c * 100, "kJ/mol": 1e3 / K.N_A,
    },
    "momentum": {
        "kg·m/s": 1.0, "eV/c": _eV / K.c, "keV/c": 1e3 * _eV / K.c,
        "MeV/c": 1e6 * _eV / K.c, "GeV/c": 1e9 * _eV / K.c,
    },
    "frequency": {"Hz": 1.0, "kHz": 1e3, "MHz": 1e6, "GHz": 1e9, "THz": 1e12, "rad/s": 1 / (2 * math.pi)},
    "angle": {"deg": math.pi / 180, "rad": 1.0, "mrad": 1e-3, "arcmin": math.pi / 10800, "arcsec": math.pi / 648000},
    "pressure": {"Pa": 1.0, "kPa": 1e3, "MPa": 1e6, "bar": 1e5, "atm": K.atm, "Torr": K.atm / 760, "psi": 6894.757293168},
    "charge": {"C": 1.0, "mC": 1e-3, "µC": 1e-6, "nC": 1e-9, "pC": 1e-12, "e": K.e},
    "current": {"A": 1.0, "mA": 1e-3, "µA": 1e-6, "kA": 1e3},
    "voltage": {"V": 1.0, "mV": 1e-3, "kV": 1e3, "MV": 1e6},
    "resistance": {"Ω": 1.0, "kΩ": 1e3, "MΩ": 1e6, "mΩ": 1e-3},
    "capacitance": {"F": 1.0, "mF": 1e-3, "µF": 1e-6, "nF": 1e-9, "pF": 1e-12},
    "inductance": {"H": 1.0, "mH": 1e-3, "µH": 1e-6, "nH": 1e-9},
    "magnetic field": {"T": 1.0, "mT": 1e-3, "µT": 1e-6, "G": 1e-4},
    "power": {"W": 1.0, "mW": 1e-3, "kW": 1e3, "MW": 1e6, "hp": 745.69987158},
    "force": {"N": 1.0, "kN": 1e3, "mN": 1e-3, "dyn": 1e-5, "lbf": 4.4482216152605},
    "number density": {"m⁻³": 1.0, "cm⁻³": 1e6},
    "temperature": {"K": None, "°C": None, "°F": None, "°R": None},
}

# Friendlier spellings people actually type on a keyboard.
ALIASES = {
    "um": "µm", "micron": "µm", "angstrom": "Å", "A": "Å", "a0": "a₀",
    "us": "µs", "uC": "µC", "uA": "µA", "uF": "µF", "uH": "µH", "uT": "µT",
    "ohm": "Ω", "kohm": "kΩ", "Mohm": "MΩ", "mohm": "mΩ",
    "m2": "m²", "cm2": "cm²", "mm2": "mm²", "m3": "m³", "cm3": "cm³", "cc": "cm³", "l": "L", "ml": "mL",
    "MeV/c2": "MeV/c²", "MeV/c^2": "MeV/c²", "GeV/c2": "GeV/c²", "GeV/c^2": "GeV/c²", "amu": "u",
    "kg*m/s": "kg·m/s", "kgm/s": "kg·m/s", "cm-1": "cm⁻¹", "cm^-1": "cm⁻¹", "1/cm": "cm⁻¹",
    "m-3": "m⁻³", "m^-3": "m⁻³", "cm-3": "cm⁻³", "cm^-3": "cm⁻³",
    "C_deg": "°C", "degC": "°C", "degF": "°F", "F_deg": "°F", "degR": "°R",
    "degree": "deg", "degrees": "deg", "°": "deg", "yr": "yr", "year": "yr", "years": "yr",
    "hartree": "Hartree", "m/s2": "m/s²", "m/s^2": "m/s²", "gauss": "G",
}


def units_for(dim):
    return list(UNITS[dim].keys())


def si_unit(dim):
    return units_for(dim)[0]


def canonical(dim, unit):
    """Return the canonical spelling of ``unit`` in ``dim`` or None."""
    table = UNITS[dim]
    if unit in table:
        return unit
    alias = ALIASES.get(unit)
    if alias in table:
        return alias
    # temperature: allow bare C / F / R
    if dim == "temperature" and unit in ("C", "F", "R"):
        return "°" + unit
    return None


def to_si(value, dim, unit):
    unit = canonical(dim, unit) or unit
    if dim == "temperature":
        return {
            "K": lambda v: v,
            "°C": lambda v: v + 273.15,
            "°F": lambda v: (v - 32) * 5 / 9 + 273.15,
            "°R": lambda v: v * 5 / 9,
        }[unit](value)
    return value * UNITS[dim][unit]


def from_si(value, dim, unit):
    unit = canonical(dim, unit) or unit
    if dim == "temperature":
        return {
            "K": lambda v: v,
            "°C": lambda v: v - 273.15,
            "°F": lambda v: (v - 273.15) * 9 / 5 + 32,
            "°R": lambda v: v * 9 / 5,
        }[unit](value)
    return value / UNITS[dim][unit]


def convert(value, dim, from_unit, to_unit):
    return from_si(to_si(value, dim, from_unit), dim, to_unit)


def find_dim(unit):
    """Guess which dimension a unit belongs to (first match wins)."""
    for dim in UNITS:
        if canonical(dim, unit):
            return dim
    return None
