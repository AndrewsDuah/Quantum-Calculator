"""The calculator framework.

A calculator is just a description of its inputs plus a plain Python function.
The GUI and the command line both build themselves from this registry, so
adding a new calculator means writing one function and one ``@calculator``
decorator. No widget code needed.
"""

from dataclasses import dataclass, field
import math
import re

from . import units
from .expr import evaluate, ExpressionError


@dataclass
class Field:
    key: str
    label: str
    dim: str = None          # a dimension from units.UNITS, or None for a plain number
    default: str = ""
    unit: str = None         # default unit (defaults to SI unit of dim)
    kind: str = "float"      # float | int | choice | text | multiline
    choices: tuple = ()
    optional: bool = False
    help: str = ""

    def __post_init__(self):
        if self.dim and not self.unit:
            self.unit = units.si_unit(self.dim)


@dataclass
class Result:
    label: str
    value: object            # float or str
    unit: str = ""
    note: str = ""


@dataclass
class Calculator:
    id: str
    category: str
    title: str
    func: callable
    fields: list
    description: str = ""
    formula: str = ""
    tags: tuple = ()

    def run(self, raw_values, raw_units=None):
        """Parse raw text inputs, convert to SI, call the physics function."""
        raw_units = raw_units or {}
        kwargs = {}
        for f in self.fields:
            text = raw_values.get(f.key, f.default)
            text = "" if text is None else str(text)
            kwargs[f.key] = parse_input(f, text, raw_units.get(f.key, f.unit))
        return self.func(**kwargs)


class InputError(ValueError):
    pass


_UNIT_SUFFIX = re.compile(r"^(.*?)[\s]+([^\s\d][^\s]*)$")


def parse_input(f, text, unit=None):
    """Turn the text typed for field ``f`` into a Python value (SI if dimensional)."""
    text = text.strip()
    if f.kind in ("text", "multiline"):
        if not text and not f.optional:
            raise InputError(f"{f.label}: please fill this in")
        return text
    if f.kind == "choice":
        if text not in f.choices:
            if not text:
                return f.choices[0]
            raise InputError(f"{f.label}: choose one of {', '.join(f.choices)}")
        return text
    if not text:
        if f.optional:
            return None
        raise InputError(f"{f.label}: please enter a value")

    # Allow a unit typed right after the number, e.g. "500 nm" or "2.5 MeV".
    if f.dim:
        m = _UNIT_SUFFIX.match(text)
        if m and units.canonical(f.dim, m.group(2)):
            text, unit = m.group(1), units.canonical(f.dim, m.group(2))
    try:
        value = evaluate(text)
    except ExpressionError as exc:
        raise InputError(f"{f.label}: {exc}") from None
    if f.kind == "int":
        if abs(value - round(value)) > 1e-9:
            raise InputError(f"{f.label}: must be a whole number")
        return int(round(value))
    if f.dim:
        value = units.to_si(value, f.dim, unit or f.unit)
    return value


REGISTRY = {}


def calculator(id, category, title, fields, description="", formula="", tags=()):
    def wrap(func):
        if id in REGISTRY:
            raise RuntimeError(f"duplicate calculator id {id}")
        REGISTRY[id] = Calculator(id, category, title, func, list(fields), description, formula, tuple(tags))
        return func
    return wrap


def categories():
    out = {}
    for calc in REGISTRY.values():
        out.setdefault(calc.category, []).append(calc)
    return out


def search(text):
    text = text.lower().strip()
    if not text:
        return list(REGISTRY.values())
    words = text.split()
    hits = []
    for c in REGISTRY.values():
        hay = " ".join([c.id, c.title, c.category, c.description, " ".join(c.tags)]).lower()
        if all(w in hay for w in words):
            hits.append(c)
    return hits


# ---------------------------------------------------------------- formatting

_PREFIXES = [(1e12, "T"), (1e9, "G"), (1e6, "M"), (1e3, "k"), (1.0, ""),
             (1e-3, "m"), (1e-6, "µ"), (1e-9, "n"), (1e-12, "p"), (1e-15, "f")]
_PREFIXABLE = {"m", "s", "Hz", "Pa", "W", "V", "A", "F", "H", "T", "N", "C", "Ω", "eV", "J", "Bq", "Wb", "V/m"}
_PREFIX_LIMITS = {"m": (1e-15, 1e3), "s": (1e-15, 1.0), "J": (1e-3, 1e12), "Hz": (1.0, 1e12)}


def fmt_number(x, sig=6):
    if x is None:
        return "—"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, int):
        return f"{x:,}" if abs(x) >= 10000 else str(x)
    if math.isnan(x):
        return "undefined"
    if math.isinf(x):
        return "∞" if x > 0 else "−∞"
    if x != 0 and (abs(x) >= 10 ** sig or abs(x) < 1e-3):
        mant, exp = f"{x:.{sig - 1}e}".split("e")
        mant = mant.rstrip("0").rstrip(".") if "." in mant else mant
        return f"{mant}×10{_superscript(int(exp))}"
    return f"{x:.{sig}g}"


def _superscript(n):
    table = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    return str(n).translate(table)


def fmt_quantity(value, unit="", sig=6):
    """Format a number with an SI prefix where that helps readability."""
    if isinstance(value, str):
        return value
    if value is None or not isinstance(value, (int, float)) or isinstance(value, bool) \
            or unit not in _PREFIXABLE or value == 0 or math.isnan(value) or math.isinf(value):
        return f"{fmt_number(value, sig)} {unit}".rstrip()
    lo, hi = _PREFIX_LIMITS.get(unit, (1e-15, 1e12))
    mag = abs(float(f"{value:.{sig}g}"))  # round first so 0.9999999 picks the same prefix as 1
    for factor, p in _PREFIXES:
        if factor < lo or factor > hi:
            continue
        if mag >= factor:
            if mag / factor >= 1000 and factor == hi:
                break
            return f"{value / factor:.{sig}g} {p}{unit}"
    return f"{fmt_number(value, sig)} {unit}"


def fmt_result(r, sig=6):
    txt = fmt_quantity(r.value, r.unit, sig)
    if r.unit == "J" and isinstance(r.value, float) and 0 < abs(r.value) < 1e-9:
        txt += f"  ({fmt_quantity(r.value / 1.602176634e-19, 'eV', sig)})"
    return txt
