"""Quantum Calculator: a physics toolkit for students.

    from quantum_calculator import run
    run("rydberg", n_up=3, n_low=2)
"""

__version__ = "2.0.0"

from .registry import REGISTRY, categories, search, fmt_result  # noqa: F401
from . import physics  # noqa: F401  (registers calculators)


def run(calc_id, units=None, **inputs):
    """Run a calculator from Python. Inputs are strings or numbers, in the field's default unit
    unless a unit is given in ``units`` or typed after the number ("500 nm")."""
    calc = REGISTRY[calc_id]
    raw = {k: str(v) for k, v in inputs.items()}
    for f in calc.fields:
        if f.key not in raw and f.optional:
            raw[f.key] = ""
    return calc.run(raw, units or {})
