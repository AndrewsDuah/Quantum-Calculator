"""Lab tools: expression evaluation, error propagation, curve fitting, statistics.

These are the things you end up doing by hand for every lab report.
"""

import math
import re

from ..registry import calculator, Field, Result, InputError
from ..expr import evaluate, ExpressionError

CAT = "Lab & Math Tools"


# ------------------------------------------------------------------ parsing

def parse_variables(text):
    """Lines like 'x = 1.20 ± 0.05' or 'L = 0.5 +- 0.001' -> {name: (value, sigma)}."""
    out = {}
    for raw in re.split(r"[\n;]", text):
        line = raw.strip()
        if not line:
            continue
        m = re.match(r"^([A-Za-z_]\w*)\s*=\s*(.+?)\s*(?:(?:±|\+/-|\+-)\s*(.+))?$", line)
        if not m:
            raise InputError(f"can't read '{line}'. Use the form  x = 1.2 ± 0.1")
        name, val, sig = m.group(1), m.group(2), m.group(3)
        try:
            v = evaluate(val)
            s = 0.0
            if sig:
                if sig.strip().endswith("%"):
                    s = abs(v) * evaluate(sig.strip()[:-1]) / 100
                else:
                    s = evaluate(sig)
        except ExpressionError as exc:
            raise InputError(f"{name}: {exc}") from None
        out[name] = (v, abs(s))
    if not out:
        raise InputError("define at least one variable")
    return out


def parse_table(text):
    """Rows of whitespace/comma separated numbers -> list of float tuples."""
    rows = []
    for raw in text.strip().splitlines():
        line = raw.split("#")[0].strip()
        if not line:
            continue
        parts = [p for p in re.split(r"[,\s;\t]+", line) if p]
        try:
            rows.append(tuple(float(evaluate(p)) for p in parts))
        except ExpressionError:
            if not rows:  # allow a header line
                continue
            raise InputError(f"bad number in row: {line}") from None
    return rows


# ------------------------------------------------------------- uncertainty

def propagate(expression, variables):
    """First-order (linear) error propagation for independent variables.

    Returns (value, sigma, {name: contribution to variance}).
    """
    vals = {k: v for k, (v, _s) in variables.items()}
    f0 = evaluate(expression, vals)
    contrib = {}
    for name, (v, s) in variables.items():
        if s == 0:
            contrib[name] = 0.0
            continue
        h = s * 1e-3 if s else 1e-8
        up = dict(vals, **{name: v + h})
        dn = dict(vals, **{name: v - h})
        deriv = (evaluate(expression, up) - evaluate(expression, dn)) / (2 * h)
        contrib[name] = (deriv * s) ** 2
    var = sum(contrib.values())
    return f0, math.sqrt(var), contrib


def round_to_uncertainty(value, sigma):
    """Round a value and its error the way lab manuals ask (1–2 significant figures)."""
    if sigma <= 0 or not math.isfinite(sigma):
        return f"{value:.6g}"
    exp = math.floor(math.log10(sigma))
    lead = sigma / 10**exp
    digits = 1 if lead >= 3 else 2
    dec = -(exp - digits + 1)
    if abs(value) >= 1e5 or abs(value) < 1e-3:
        e = math.floor(math.log10(abs(value))) if value else exp
        scale = 10**e
        d = max(0, e - (exp - digits + 1))
        return f"({value / scale:.{d}f} ± {sigma / scale:.{d}f})×10^{e}"
    if dec > 0:
        return f"{value:.{dec}f} ± {sigma:.{dec}f}"
    r = round(value, dec)
    return f"{r:.0f} ± {round(sigma, dec):.0f}"


@calculator(
    "evaluate", CAT, "Scientific calculator (with constants)",
    [Field("expr", "Expression", None, "h*c/(500*nm) / eV", kind="text")],
    description="Type any formula. All the constants in the Constants tab work (c, h, hbar, e, k_B, "
                "m_e, m_p, N_A, eps0, mu0, G, a0, …), plus unit multipliers like nm, eV, MeV, and "
                "functions sin, cos, sqrt, exp, ln, log10, sind, gamma, erf, … Use ^ or ** for powers.",
    tags=("calculator", "expression", "formula", "math"))
def evaluate_calc(expr):
    try:
        v = evaluate(expr)
    except ExpressionError as exc:
        raise InputError(str(exc)) from None
    return [Result("Result", v)]


@calculator(
    "propagate", CAT, "Uncertainty (error) propagation",
    [Field("expr", "Formula", None, "4*pi^2*L/T^2", kind="text"),
     Field("vars", "Variables (one per line: name = value ± error)", None,
           "L = 0.750 ± 0.002\nT = 1.738 ± 0.005", kind="multiline")],
    formula="σ_f² = Σ (∂f/∂xᵢ)² σᵢ²",
    description="Standard first-order propagation for independent errors. Errors can be absolute "
                "(± 0.01) or relative (± 2%). The breakdown shows which measurement dominates, i.e. "
                "where to spend effort improving your experiment.",
    tags=("error analysis", "lab report", "uncertainty", "sigma", "measurement"))
def propagate_calc(expr, vars):
    variables = parse_variables(vars)
    try:
        f, s, contrib = propagate(expr, variables)
    except ExpressionError as exc:
        raise InputError(str(exc)) from None
    total = sum(contrib.values()) or 1
    out = [Result("Result", round_to_uncertainty(f, s)), Result("Value", f), Result("Uncertainty σ", s),
           Result("Relative uncertainty", f"{abs(s / f) * 100:.3g} %" if f else "—")]
    for name, c in sorted(contrib.items(), key=lambda kv: -kv[1]):
        out.append(Result(f"Share of variance from {name}", f"{c / total * 100:.1f} %"))
    return out


def linear_fit(xs, ys, sig=None):
    """Weighted least-squares straight line y = a + b x.

    Returns dict with slope, intercept, their errors, chi2, dof, r2.
    If no y-errors are given the errors are estimated from the scatter.
    """
    n = len(xs)
    if n < 2:
        raise InputError("need at least two points")
    w = [1 / s**2 for s in sig] if sig else [1.0] * n
    S = sum(w)
    Sx = sum(wi * x for wi, x in zip(w, xs))
    Sy = sum(wi * y for wi, y in zip(w, ys))
    Sxx = sum(wi * x * x for wi, x in zip(w, xs))
    Sxy = sum(wi * x * y for wi, x, y in zip(w, xs, ys))
    D = S * Sxx - Sx**2
    if D == 0:
        raise InputError("all x values are the same")
    b = (S * Sxy - Sx * Sy) / D
    a = (Sxx * Sy - Sx * Sxy) / D
    resid = [y - (a + b * x) for x, y in zip(xs, ys)]
    chi2 = sum(wi * r**2 for wi, r in zip(w, resid))
    dof = n - 2
    sa, sb = math.sqrt(Sxx / D), math.sqrt(S / D)
    if not sig:
        scale = math.sqrt(chi2 / dof) if dof > 0 else 0.0
        sa, sb = sa * scale, sb * scale
    ybar = sum(ys) / n
    ss_tot = sum((y - ybar) ** 2 for y in ys)
    r2 = 1 - sum(r**2 for r in resid) / ss_tot if ss_tot else 1.0
    return dict(slope=b, intercept=a, s_slope=sb, s_intercept=sa, chi2=chi2, dof=dof, r2=r2,
                weighted=bool(sig), resid=resid)


@calculator(
    "linear_fit", CAT, "Linear least-squares fit",
    [Field("data", "Data: x  y  [σ_y]  (one row per line)", None,
           "0.1 0.52 0.03\n0.2 0.98 0.03\n0.3 1.55 0.04\n0.4 2.02 0.04\n0.5 2.47 0.05", kind="multiline")],
    formula="y = a + b x,   minimise χ² = Σ [(yᵢ − a − bxᵢ)/σᵢ]²",
    description="Paste two or three columns straight from a spreadsheet. With a third column the fit "
                "is weighted and χ² tells you whether your error bars are believable (χ²/dof ≈ 1). "
                "Plot it on the Plots tab with 'Data + linear fit'.",
    tags=("regression", "least squares", "chi squared", "slope", "lab report", "graph"))
def linear_fit_calc(data):
    rows = parse_table(data)
    if any(len(r) < 2 for r in rows):
        raise InputError("each row needs at least x and y")
    xs = [r[0] for r in rows]
    ys = [r[1] for r in rows]
    sig = [r[2] for r in rows] if all(len(r) >= 3 for r in rows) else None
    if sig and any(s <= 0 for s in sig):
        raise InputError("σ_y must be positive")
    fit = linear_fit(xs, ys, sig)
    out = [Result("Slope b", round_to_uncertainty(fit["slope"], fit["s_slope"])),
           Result("Intercept a", round_to_uncertainty(fit["intercept"], fit["s_intercept"])),
           Result("Slope (full precision)", fit["slope"]), Result("Intercept (full precision)", fit["intercept"]),
           Result("R²", fit["r2"]), Result("Points", len(xs))]
    if fit["weighted"]:
        out += [Result("χ²", fit["chi2"]), Result("Degrees of freedom", fit["dof"]),
                Result("Reduced χ²", fit["chi2"] / fit["dof"] if fit["dof"] else math.nan)]
    else:
        out.append(Result("Note", "no σ_y column, so the errors are estimated from the scatter"))
    return out


@calculator(
    "statistics", CAT, "Statistics of repeated measurements",
    [Field("data", "Values (spaces, commas or new lines)", None,
           "9.78 9.83 9.81 9.79 9.85 9.80 9.82", kind="multiline")],
    formula="x̄ = Σx/N,   s = √[Σ(x−x̄)²/(N−1)],   σ_x̄ = s/√N",
    tags=("mean", "standard deviation", "standard error", "average", "lab"))
def statistics(data):
    vals = [v for row in parse_table(data) for v in row]
    n = len(vals)
    if n < 2:
        raise InputError("need at least two values")
    mean = sum(vals) / n
    s = math.sqrt(sum((v - mean) ** 2 for v in vals) / (n - 1))
    srt = sorted(vals)
    med = srt[n // 2] if n % 2 else (srt[n // 2 - 1] + srt[n // 2]) / 2
    return [Result("Result (mean ± standard error)", round_to_uncertainty(mean, s / math.sqrt(n))),
            Result("N", n), Result("Mean", mean), Result("Sample std deviation s", s),
            Result("Standard error s/√N", s / math.sqrt(n)), Result("Median", med),
            Result("Min", srt[0]), Result("Max", srt[-1])]


@calculator(
    "compare", CAT, "Percent error & agreement test",
    [Field("measured", "Measured value", None, "9.79"),
     Field("sigma", "Its uncertainty (optional)", None, "0.02", optional=True),
     Field("accepted", "Accepted / other value", None, "9.81"),
     Field("sigma2", "Its uncertainty (optional)", None, "", optional=True)],
    formula="% error = |meas − acc| / |acc| × 100,   t = |a − b| / √(σ_a² + σ_b²)",
    description="t < 2 is usually taken to mean the two values agree within their errors.",
    tags=("percent difference", "discrepancy", "lab report", "agreement", "sigma"))
def compare(measured, sigma, accepted, sigma2):
    out = []
    if accepted:
        out.append(Result("Percent error", f"{abs(measured - accepted) / abs(accepted) * 100:.4g} %"))
    out.append(Result("Percent difference",
                      f"{abs(measured - accepted) / (abs(measured + accepted) / 2) * 100:.4g} %"
                      if measured + accepted else "—"))
    comb = math.hypot(sigma or 0, sigma2 or 0)
    if comb:
        t = abs(measured - accepted) / comb
        out += [Result("Discrepancy in σ (t)", t),
                Result("Verdict", "agree (t < 2)" if t < 2 else "tension (2 ≤ t < 3)" if t < 3 else "disagree (t ≥ 3)")]
    return out
