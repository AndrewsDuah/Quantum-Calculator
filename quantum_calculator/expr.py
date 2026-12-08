"""A small, safe math-expression evaluator.

Used everywhere an input box accepts a number, so you can type things like
``2*pi``, ``0.5*c``, ``sqrt(2)*hbar`` or ``13.6/4``. It walks the Python AST
and only allows arithmetic, whitelisted functions and known names, so it never
calls ``eval`` on raw text.
"""

import ast
import math
import operator

from . import constants as K

FUNCTIONS = {
    "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "asin": math.asin, "acos": math.acos, "atan": math.atan, "atan2": math.atan2,
    "arcsin": math.asin, "arccos": math.acos, "arctan": math.atan,
    "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
    "asinh": math.asinh, "acosh": math.acosh, "atanh": math.atanh,
    "exp": math.exp, "log": math.log, "ln": math.log, "log10": math.log10, "log2": math.log2,
    "sqrt": math.sqrt, "cbrt": lambda x: math.copysign(abs(x) ** (1 / 3), x),
    "abs": abs, "floor": math.floor, "ceil": math.ceil, "round": round,
    "factorial": lambda n: math.factorial(int(n)), "gamma": math.gamma, "erf": math.erf,
    "erfc": math.erfc, "hypot": math.hypot, "deg": math.degrees, "rad": math.radians,
    "degrees": math.degrees, "radians": math.radians, "min": min, "max": max,
    "sind": lambda x: math.sin(math.radians(x)), "cosd": lambda x: math.cos(math.radians(x)),
    "tand": lambda x: math.tan(math.radians(x)),
    "comb": lambda n, k: math.comb(int(n), int(k)),
}

NAMES = {name: val for name, (val, _unit, _desc) in K.TABLE.items()}
NAMES.update({
    "pi": math.pi, "tau": math.tau, "inf": math.inf,
    "kB": K.k_B, "NA": K.N_A, "epsilon0": K.eps0,
    # unit multipliers, so "500*nm" or "13.6*eV" just work
    "eV": K.eV, "keV": 1e3 * K.eV, "MeV": 1e6 * K.eV, "GeV": 1e9 * K.eV,
    "km": 1e3, "cm": 1e-2, "mm": 1e-3, "um": 1e-6, "nm": 1e-9, "pm": 1e-12, "fm": 1e-15,
    "angstrom": 1e-10, "ns": 1e-9, "us": 1e-6, "ms": 1e-3,
})

_BINOPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}


class ExpressionError(ValueError):
    pass


def _prepare(text):
    text = text.strip()
    text = text.replace("^", "**").replace("×", "*").replace("·", "*").replace("−", "-")
    text = text.replace("π", "pi").replace("ħ", "hbar")
    return text


def evaluate(text, variables=None):
    """Evaluate ``text`` and return a float. ``variables`` adds extra names."""
    if text is None or not str(text).strip():
        raise ExpressionError("empty expression")
    names = dict(NAMES)
    if variables:
        names.update(variables)
    try:
        tree = ast.parse(_prepare(str(text)), mode="eval")
    except SyntaxError:
        raise ExpressionError(f"can't read '{text}'") from None

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
            left, right = ev(node.left), ev(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1e4:
                raise ExpressionError("exponent too large")
            return _BINOPS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
            return _UNARY[type(node.op)](ev(node.operand))
        if isinstance(node, ast.Name):
            if node.id in names:
                return names[node.id]
            raise ExpressionError(f"unknown name '{node.id}'")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            fn = FUNCTIONS.get(node.func.id)
            if fn is None:
                raise ExpressionError(f"unknown function '{node.func.id}'")
            if node.keywords:
                raise ExpressionError("keyword arguments are not supported")
            return fn(*[ev(a) for a in node.args])
        raise ExpressionError(f"'{text}' contains something I don't evaluate")

    try:
        value = ev(tree)
    except ExpressionError:
        raise
    except ZeroDivisionError:
        raise ExpressionError("division by zero") from None
    except (ValueError, OverflowError, TypeError) as exc:
        raise ExpressionError(f"math error in '{text}': {exc}") from None
    if isinstance(value, complex):
        raise ExpressionError("result is complex")
    return float(value)


def compile_function(text, var="x"):
    """Return f(x) for plotting a user expression. Validates once up front."""
    def f(x):
        return evaluate(text, {var: x})
    try:
        f(1.0)  # catch typos and unknown names before plotting
    except ExpressionError as exc:
        msg = str(exc)
        if not (msg.startswith("math error") or msg.startswith("division")):
            raise
    return f
