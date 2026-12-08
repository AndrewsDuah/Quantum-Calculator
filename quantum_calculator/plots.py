"""Plot definitions.

Each plot is a function that returns plain lists of numbers. The GUI hands
those to matplotlib, and keeping the maths here means it can be tested
without a display.
"""

from dataclasses import dataclass
import math

from . import constants as K
from .registry import Field, parse_input, InputError
from .expr import compile_function, evaluate, ExpressionError
from .physics.nuclear import semf_binding
from .physics.nuclides import MASSES, parse_nuclide, M_H1, M_NEUTRON
from .physics.lab import parse_table, linear_fit


@dataclass
class Plot:
    id: str
    title: str
    fields: list
    func: callable
    description: str = ""

    def run(self, raw_values, raw_units=None):
        raw_units = raw_units or {}
        kwargs = {f.key: parse_input(f, str(raw_values.get(f.key, f.default)), raw_units.get(f.key, f.unit))
                  for f in self.fields}
        return self.func(**kwargs)


@dataclass
class Figure:
    xlabel: str
    ylabel: str
    series: list            # [(label, xs, ys, style)] style: "line" | "points" | "dashed" | "errorbar"
    title: str = ""
    hlines: tuple = ()
    yerr: dict = None       # label -> list of errors
    logy: bool = False


PLOTS = {}


def plot(id, title, fields, description=""):
    def wrap(func):
        PLOTS[id] = Plot(id, title, list(fields), func, description)
        return func
    return wrap


def linspace(a, b, n=400):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def _int_list(text, lo=0):
    try:
        vals = [int(evaluate(t)) for t in text.replace(";", ",").split(",") if t.strip()]
    except ExpressionError as exc:
        raise InputError(str(exc)) from None
    if not vals or min(vals) < lo:
        raise InputError(f"enter whole numbers ≥ {lo}, separated by commas")
    return vals


def _float_list(text):
    try:
        vals = [evaluate(t) for t in text.replace(";", ",").split(",") if t.strip()]
    except ExpressionError as exc:
        raise InputError(str(exc)) from None
    if not vals:
        raise InputError("enter at least one value")
    return vals


# ---------------------------------------------------------------- special functions

def hermite(n, x):
    """Physicists' Hermite polynomial Hₙ(x) by recurrence."""
    h0, h1 = 1.0, 2 * x
    if n == 0:
        return h0
    for k in range(1, n):
        h0, h1 = h1, 2 * x * h1 - 2 * k * h0
    return h1


def qho_psi(n, xi):
    """Normalised oscillator eigenfunction in units of the length scale √(ħ/mω)."""
    norm = 1 / math.sqrt(2**n * math.factorial(n)) * math.pi ** -0.25
    return norm * hermite(n, xi) * math.exp(-xi * xi / 2)


def laguerre(n, alpha, x):
    """Generalised Laguerre polynomial L_n^α(x)."""
    if n == 0:
        return 1.0
    l0, l1 = 1.0, 1 + alpha - x
    for k in range(1, n):
        l0, l1 = l1, ((2 * k + 1 + alpha - x) * l1 - (k + alpha) * l0) / (k + 1)
    return l1


def hydrogen_R(n, l, r):
    """Radial wavefunction R_nl(r) with r in Bohr radii (Z = 1)."""
    rho = 2 * r / n
    norm = math.sqrt((2 / n) ** 3 * math.factorial(n - l - 1) / (2 * n * math.factorial(n + l)))
    return norm * math.exp(-rho / 2) * rho**l * laguerre(n - l - 1, 2 * l + 1, rho)


# ---------------------------------------------------------------- plots

@plot("function", "Plot any function f(x)",
      [Field("expr", "f(x) (separate several with ;)", None, "sin(x)/x; exp(-x^2/4)", kind="text"),
       Field("xmin", "x from", None, "-10"), Field("xmax", "x to", None, "10")],
      "Graph one or more expressions. Constants like hbar, c, m_e are available.")
def plot_function(expr, xmin, xmax):
    if xmax <= xmin:
        raise InputError("x range is empty")
    xs = linspace(xmin, xmax, 800)
    series = []
    for part in expr.split(";"):
        part = part.strip()
        if not part:
            continue
        try:
            f = compile_function(part)
        except ExpressionError as exc:
            raise InputError(str(exc)) from None
        ys = []
        for x in xs:
            try:
                ys.append(f(x))
            except ExpressionError:
                ys.append(math.nan)
        series.append((part, xs, ys, "line"))
    return Figure("x", "f(x)", series)


@plot("box", "Particle in a box: wavefunctions",
      [Field("levels", "Levels n (comma separated)", None, "1, 2, 3", kind="text"),
       Field("prob", "Show", None, "ψ (offset by energy)", kind="choice",
             choices=("ψ (offset by energy)", "|ψ|² (offset by energy)"))])
def plot_box(levels, prob):
    ns = _int_list(levels, 1)
    xs = linspace(0, 1, 400)
    series = []
    for n in ns:
        f = (lambda x: math.sqrt(2) * math.sin(n * math.pi * x)) if prob.startswith("ψ") \
            else (lambda x: 2 * math.sin(n * math.pi * x) ** 2)
        series.append((f"n = {n}", xs, [n * n + 0.4 * f(x) for x in xs], "line"))
    return Figure("x / L", "E / E₁  (curves offset to their energy)", series,
                  hlines=tuple(n * n for n in ns))


@plot("qho", "Harmonic oscillator: wavefunctions",
      [Field("levels", "Levels n (comma separated)", None, "0, 1, 2, 3", kind="text"),
       Field("prob", "Show", None, "ψ", kind="choice", choices=("ψ", "|ψ|²"))])
def plot_qho(levels, prob):
    ns = _int_list(levels, 0)
    if max(ns) > 60:
        raise InputError("keep n ≤ 60")
    lim = math.sqrt(2 * max(ns) + 1) + 2.5
    xs = linspace(-lim, lim, 600)
    series = [("V = ½x²", xs, [0.5 * x * x for x in xs], "dashed")]
    for n in ns:
        g = (lambda x: qho_psi(n, x)) if prob == "ψ" else (lambda x: qho_psi(n, x) ** 2)
        series.append((f"n = {n}", xs, [n + 0.5 + 0.8 * g(x) for x in xs], "line"))
    return Figure("x / √(ħ/mω)", "E / ħω  (curves offset to their energy)", series,
                  hlines=tuple(n + 0.5 for n in ns))


@plot("hydrogen", "Hydrogen atom: radial probability",
      [Field("n", "n", None, "3", kind="int"),
       Field("ls", "l values (comma separated, blank = all)", None, "", kind="text", optional=True)],
      "P(r) = r²|R_nl(r)|². The peak of the 1s curve sits exactly at one Bohr radius.")
def plot_hydrogen(n, ls):
    if not 1 <= n <= 15:
        raise InputError("n must be between 1 and 15")
    lvals = _int_list(ls, 0) if ls else list(range(n))
    if max(lvals) >= n:
        raise InputError("need l < n")
    xs = linspace(0, 2.2 * n * n + 6, 700)
    letters = "spdfghiklmnoqrt"
    series = [(f"{n}{letters[l]}", xs, [r * r * hydrogen_R(n, l, r) ** 2 for r in xs], "line") for l in lvals]
    return Figure("r / a₀", "r² |R(r)|²  (per a₀)", series)


@plot("blackbody", "Blackbody spectra (Planck's law)",
      [Field("temps", "Temperatures in K (comma separated)", None, "3000, 4000, 5000, 5778", kind="text"),
       Field("lmax", "Wavelength range up to", "length", "3000", "nm")])
def plot_blackbody(temps, lmax):
    Ts = _float_list(temps)
    if min(Ts) <= 0 or lmax <= 0:
        raise InputError("temperatures and range must be positive")
    xs = linspace(lmax / 500, lmax, 500)
    series = []
    for T in Ts:
        ys = []
        for lam in xs:
            x = K.h * K.c / (lam * K.k_B * T)
            ys.append(2 * K.h * K.c**2 / lam**5 / math.expm1(x) * 1e-9 * 1e-3 if x < 700 else 0.0)
        series.append((f"{T:g} K", [x * 1e9 for x in xs], ys, "line"))
    return Figure("wavelength (nm)", "spectral radiance (kW·sr⁻¹·m⁻²·nm⁻¹)", series)


@plot("decay", "Radioactive decay chain (parent → daughter)",
      [Field("t1", "Parent half-life", "time", "1", "h"),
       Field("t2", "Daughter half-life (blank = stable)", "time", "0.25", "h", optional=True),
       Field("span", "Plot up to", "time", "6", "h")],
      "Bateman solution for a two-step chain; the daughter population rises then falls.")
def plot_decay(t1, t2, span):
    if t1 <= 0 or span <= 0:
        raise InputError("times must be positive")
    l1 = math.log(2) / t1
    ts = linspace(0, span, 400)
    parent = [math.exp(-l1 * t) for t in ts]
    series = [("parent", ts, parent, "line")]
    if t2:
        l2 = math.log(2) / t2
        if abs(l1 - l2) < 1e-12 * l1:
            d = [l1 * t * math.exp(-l1 * t) for t in ts]
        else:
            d = [l1 / (l2 - l1) * (math.exp(-l1 * t) - math.exp(-l2 * t)) for t in ts]
        series.append(("daughter", ts, d, "line"))
        series.append(("stable end product", ts, [1 - p - q for p, q in zip(parent, d)], "dashed"))
    else:
        series.append(("daughter (stable)", ts, [1 - p for p in parent], "line"))
    scale = 3600 if span >= 3600 else 1
    unit = "h" if scale == 3600 else "s"
    return Figure(f"time ({unit})", "fraction of initial parent nuclei",
                  [(lab, [t / scale for t in xs], ys, st) for lab, xs, ys, st in series])


@plot("binding_curve", "Binding energy per nucleon",
      [Field("amax", "Up to mass number", None, "240", kind="int")],
      "Liquid-drop prediction along the valley of stability, with measured values from the built-in table.")
def plot_binding_curve(amax):
    As = list(range(4, max(amax, 10) + 1))
    ys = []
    for A in As:
        Z = max(1, round(A / (2 + 0.0153 * A ** (2 / 3))))
        ys.append(semf_binding(Z, A)[0] / A)
    pts_x, pts_y = [], []
    for name, m in MASSES.items():
        _, Z, A = parse_nuclide(name)
        if A <= amax:
            pts_x.append(A)
            pts_y.append((Z * M_H1 + (A - Z) * M_NEUTRON - m) * K.u_MeV / A)
    return Figure("mass number A", "B/A (MeV)",
                  [("liquid-drop model", As, ys, "line"), ("measured (AME2020)", pts_x, pts_y, "points")])


@plot("tunneling", "Barrier transmission vs energy",
      [Field("V0", "Barrier height V₀", "energy", "10", "eV"),
       Field("a", "Barrier width", "length", "0.3", "nm"),
       Field("m", "Particle mass", "mass", "1", "m_e"),
       Field("emax", "Plot up to E/V₀ =", None, "4")])
def plot_tunneling(V0, a, m, emax):
    if V0 <= 0 or a <= 0 or m <= 0 or emax <= 0:
        raise InputError("inputs must be positive")
    from .physics.quantum import barrier
    xs = linspace(emax / 1000, emax, 600)
    ys = [barrier(x * V0, V0, a, m)[0].value if abs(x - 1) > 1e-9 else math.nan for x in xs]
    return Figure("E / V₀", "transmission T", [("T(E)", xs, ys, "line")])


@plot("maxwell", "Maxwell–Boltzmann speed distribution",
      [Field("temps", "Temperatures in K (comma separated)", None, "100, 300, 1000", kind="text"),
       Field("M", "Molar mass (g/mol)", None, "28")])
def plot_maxwell(temps, M):
    Ts = _float_list(temps)
    if min(Ts) <= 0 or M <= 0:
        raise InputError("inputs must be positive")
    m = M / 1000 / K.N_A
    vmax = 4 * math.sqrt(2 * K.k_B * max(Ts) / m)
    vs = linspace(0, vmax, 500)
    series = []
    for T in Ts:
        a = m / (2 * K.k_B * T)
        series.append((f"{T:g} K", vs, [4 * math.pi * (a / math.pi) ** 1.5 * v * v * math.exp(-a * v * v) * 1e3
                                        for v in vs], "line"))
    return Figure("speed (m/s)", "f(v)  (per km/s)", series)


@plot("fermi_dirac", "Fermi–Dirac distribution",
      [Field("EF", "Fermi energy", "energy", "5", "eV"),
       Field("temps", "Temperatures in K (comma separated)", None, "0, 1000, 5000, 20000", kind="text")])
def plot_fermi_dirac(EF, temps):
    Ts = _float_list(temps)
    xs = linspace(0, 2 * EF, 600)
    series = []
    for T in Ts:
        if T <= 0:
            ys = [1.0 if E < EF else 0.5 if E == EF else 0.0 for E in xs]
        else:
            ys = [1 / (math.exp(min((E - EF) / (K.k_B * T), 700)) + 1) for E in xs]
        series.append((f"{T:g} K", [E / K.eV for E in xs], ys, "line"))
    return Figure("energy (eV)", "occupation f(E)", series)


@plot("rlc", "RLC resonance curve",
      [Field("R", "Resistance values (Ω, comma separated)", None, "5, 20, 60", kind="text"),
       Field("L", "Inductance", "inductance", "10", "mH"),
       Field("C", "Capacitance", "capacitance", "1", "µF")])
def plot_rlc(R, L, C):
    Rs = _float_list(R)
    if min(Rs) <= 0 or L <= 0 or C <= 0:
        raise InputError("inputs must be positive")
    f0 = 1 / (2 * math.pi * math.sqrt(L * C))
    fs = linspace(f0 / 5, f0 * 3, 800)
    series = []
    for r in Rs:
        ys = []
        for f in fs:
            w = 2 * math.pi * f
            ys.append(r / math.hypot(r, w * L - 1 / (w * C)))
        series.append((f"R = {r:g} Ω", fs, ys, "line"))
    return Figure("frequency (Hz)", "I / I_max", series)


@plot("slits", "Single, double & multi-slit intensity",
      [Field("lam", "Wavelength", "length", "633", "nm"),
       Field("a", "Slit width", "length", "0.04", "mm"),
       Field("d", "Slit separation", "length", "0.2", "mm"),
       Field("N", "Number of slits", None, "2", kind="int"),
       Field("L", "Screen distance", "length", "1", "m")])
def plot_slits(lam, a, d, N, L):
    if min(lam, a, d, L) <= 0 or N < 1:
        raise InputError("inputs must be positive")
    ymax = 2.5 * lam * L / a
    ys_screen = linspace(-ymax, ymax, 2001)
    env, full = [], []
    for y in ys_screen:
        th = math.atan2(y, L)
        beta = math.pi * a * math.sin(th) / lam
        alpha = math.pi * d * math.sin(th) / lam
        s = 1.0 if abs(beta) < 1e-12 else (math.sin(beta) / beta) ** 2
        if N == 1 or abs(math.sin(alpha)) < 1e-12:
            m = 1.0
        else:
            m = (math.sin(N * alpha) / (N * math.sin(alpha))) ** 2
        env.append(s)
        full.append(s * m)
    mm = [y * 1e3 for y in ys_screen]
    return Figure("position on screen (mm)", "relative intensity",
                  [(f"{N} slit{'s' if N > 1 else ''}", mm, full, "line"), ("single-slit envelope", mm, env, "dashed")])


@plot("gamma", "Lorentz factor γ vs speed",
      [Field("bmax", "β up to", None, "0.99")])
def plot_gamma(bmax):
    if not 0 < bmax < 1:
        raise InputError("β must be between 0 and 1")
    bs = linspace(0, bmax, 500)
    return Figure("β = v/c", "γ", [("γ = 1/√(1−β²)", bs, [1 / math.sqrt(1 - b * b) for b in bs], "line"),
                                    ("Newtonian KE/mc² + 1", bs, [1 + b * b / 2 for b in bs], "dashed")])


@plot("heat_capacity", "Heat capacity of a solid (Debye vs Einstein)",
      [Field("theta", "Debye temperature θ_D", "temperature", "343", "K")])
def plot_heat_capacity(theta):
    from .physics.thermo import debye_cv, einstein_cv
    if theta <= 0:
        raise InputError("θ must be positive")
    Ts = linspace(theta / 200, 1.5 * theta, 200)
    return Figure("T (K)", "C_V / 3R",
                  [("Debye", Ts, [debye_cv(T, theta) / (3 * K.R) for T in Ts], "line"),
                   ("Einstein (θ_E = θ_D)", Ts, [einstein_cv(T, theta) / (3 * K.R) for T in Ts], "dashed")],
                  hlines=(1.0,))


@plot("fit", "Data + linear fit",
      [Field("data", "Data: x  y  [σ_y]", None,
             "0.1 0.52 0.03\n0.2 0.98 0.03\n0.3 1.55 0.04\n0.4 2.02 0.04\n0.5 2.47 0.05", kind="multiline")],
      "Paste your lab data. Error bars are drawn if you give a third column.")
def plot_fit(data):
    rows = parse_table(data)
    if len(rows) < 2 or any(len(r) < 2 for r in rows):
        raise InputError("need at least two rows of x y")
    xs = [r[0] for r in rows]
    ys = [r[1] for r in rows]
    sig = [r[2] for r in rows] if all(len(r) >= 3 for r in rows) else None
    fit = linear_fit(xs, ys, sig)
    lo, hi = min(xs), max(xs)
    pad = (hi - lo) * 0.05
    fx = [lo - pad, hi + pad]
    fy = [fit["intercept"] + fit["slope"] * x for x in fx]
    label = f"y = ({fit['slope']:.4g} ± {fit['s_slope']:.2g}) x + ({fit['intercept']:.4g} ± {fit['s_intercept']:.2g})"
    fig = Figure("x", "y", [("data", xs, ys, "errorbar" if sig else "points"), (label, fx, fy, "line")])
    if sig:
        fig.yerr = {"data": sig}
    return fig
