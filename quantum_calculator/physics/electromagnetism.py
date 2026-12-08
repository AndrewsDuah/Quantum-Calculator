"""Electricity and magnetism."""

import math

from .. import constants as K
from ..registry import calculator, Field, Result, InputError
from ..expr import evaluate

CAT = "Electromagnetism"


@calculator(
    "coulomb", CAT, "Coulomb's law: force, field, potential",
    [Field("q1", "Charge q₁", "charge", "1", "µC"),
     Field("q2", "Charge q₂", "charge", "-2", "µC"),
     Field("r", "Separation r", "length", "10", "cm"),
     Field("er", "Relative permittivity εᵣ", None, "1")],
    formula="F = q₁q₂ / (4πε₀εᵣ r²)",
    tags=("electric force", "electric field", "point charge", "potential energy"))
def coulomb(q1, q2, r, er):
    if r <= 0 or er <= 0:
        raise InputError("r and εᵣ must be positive")
    k = K.k_e / er
    F = k * q1 * q2 / r**2
    return [Result("Force F (negative = attractive)", F, "N"),
            Result("Field of q₁ at r", k * q1 / r**2, "V/m"),
            Result("Potential of q₁ at r", k * q1 / r, "V"),
            Result("Potential energy U", k * q1 * q2 / r, "J")]


@calculator(
    "capacitor", CAT, "Parallel-plate capacitor",
    [Field("A", "Plate area", "area", "1", "cm²"),
     Field("d", "Plate gap d", "length", "1", "mm"),
     Field("er", "Dielectric constant εᵣ", None, "1"),
     Field("V", "Voltage", "voltage", "12", "V")],
    formula="C = εᵣε₀A/d,   Q = CV,   U = ½CV²",
    tags=("capacitance", "dielectric", "stored energy"))
def capacitor(A, d, er, V):
    if A <= 0 or d <= 0 or er <= 0:
        raise InputError("area, gap and εᵣ must be positive")
    C = er * K.eps0 * A / d
    return [Result("Capacitance C", C, "F"), Result("Charge Q", C * V, "C"),
            Result("Field between plates", V / d, "V/m"),
            Result("Surface charge density", C * V / A, "C/m²"),
            Result("Stored energy", 0.5 * C * V**2, "J")]


@calculator(
    "rc", CAT, "RC circuit (charging / discharging)",
    [Field("R", "Resistance", "resistance", "10", "kΩ"),
     Field("C", "Capacitance", "capacitance", "100", "µF"),
     Field("V0", "Supply / initial voltage", "voltage", "9", "V"),
     Field("t", "Time t", "time", "1", "s")],
    formula="τ = RC,   V_charge = V₀(1 − e^{−t/τ}),   V_discharge = V₀e^{−t/τ}",
    tags=("time constant", "exponential", "circuit"))
def rc(R, C, V0, t):
    if R <= 0 or C <= 0:
        raise InputError("R and C must be positive")
    tau = R * C
    x = math.exp(-t / tau)
    return [Result("Time constant τ", tau, "s"),
            Result("Charging: capacitor voltage", V0 * (1 - x), "V"),
            Result("Discharging: capacitor voltage", V0 * x, "V"),
            Result("Current magnitude", V0 / R * x, "A"),
            Result("Half-life τ ln2", tau * math.log(2), "s"),
            Result("Charge at t (charging)", C * V0 * (1 - x), "C")]


@calculator(
    "rlc", CAT, "Series RLC circuit",
    [Field("R", "Resistance", "resistance", "10", "Ω"),
     Field("L", "Inductance", "inductance", "10", "mH"),
     Field("C", "Capacitance", "capacitance", "1", "µF"),
     Field("f", "Drive frequency (optional)", "frequency", "", "Hz", optional=True),
     Field("V", "Drive amplitude", "voltage", "1", "V")],
    formula="ω₀ = 1/√(LC),   Q = (1/R)√(L/C),   Z = R + i(ωL − 1/ωC)",
    tags=("resonance", "ac circuit", "impedance", "damping", "quality factor", "lc"))
def rlc(R, L, C, f, V):
    if R < 0 or L <= 0 or C <= 0:
        raise InputError("L and C must be positive, R ≥ 0")
    w0 = 1 / math.sqrt(L * C)
    alpha = R / (2 * L)
    Q = math.sqrt(L / C) / R if R > 0 else math.inf
    if alpha < w0:
        regime = f"underdamped (ω_d = {math.sqrt(w0**2 - alpha**2):.4g} rad/s)"
    elif alpha == w0:
        regime = "critically damped"
    else:
        regime = "overdamped"
    out = [Result("Resonant frequency f₀", w0 / (2 * math.pi), "Hz"),
           Result("ω₀", w0, "rad/s"),
           Result("Quality factor Q", Q),
           Result("Bandwidth Δf = f₀/Q", w0 / (2 * math.pi) / Q if Q != math.inf else 0.0, "Hz"),
           Result("Damping rate α = R/2L", alpha, "1/s"),
           Result("Free response", regime)]
    if f:
        w = 2 * math.pi * f
        XL, XC = w * L, 1 / (w * C)
        Z = math.hypot(R, XL - XC)
        out += [Result("X_L", XL, "Ω"), Result("X_C", XC, "Ω"), Result("|Z|", Z, "Ω"),
                Result("Phase (V ahead of I)", math.degrees(math.atan2(XL - XC, R)), "deg"),
                Result("Current amplitude", V / Z if Z else math.inf, "A"),
                Result("Average power", 0.5 * (V / Z) ** 2 * R if Z else math.inf, "W")]
    return out


@calculator(
    "bfield", CAT, "Magnetic field of currents",
    [Field("geometry", "Geometry", None, "long straight wire", kind="choice",
           choices=("long straight wire", "centre of circular loop", "on axis of loop", "solenoid", "toroid")),
     Field("I", "Current I", "current", "5", "A"),
     Field("r", "Distance (wire) / loop radius / toroid radius", "length", "2", "cm"),
     Field("z", "Axial distance (loop only)", "length", "0", "cm"),
     Field("N", "Turns", None, "1"),
     Field("length", "Solenoid length", "length", "10", "cm")],
    formula="wire μ₀I/2πr · loop μ₀NI/2R · solenoid μ₀NI/ℓ · toroid μ₀NI/2πr",
    tags=("biot savart", "ampere", "magnetic field", "coil"))
def bfield(geometry, I, r, z, N, length):
    if r <= 0:
        raise InputError("distance/radius must be positive")
    if geometry == "long straight wire":
        B = K.mu0 * I / (2 * math.pi * r)
    elif geometry == "centre of circular loop":
        B = K.mu0 * N * I / (2 * r)
    elif geometry == "on axis of loop":
        B = K.mu0 * N * I * r**2 / (2 * (r**2 + z**2) ** 1.5)
    elif geometry == "solenoid":
        if length <= 0:
            raise InputError("solenoid length must be positive")
        B = K.mu0 * N * I / length
    else:
        B = K.mu0 * N * I / (2 * math.pi * r)
    return [Result("Magnetic field B", B, "T"), Result("…in gauss", B * 1e4, "G"),
            Result("Energy density B²/2μ₀", B**2 / (2 * K.mu0), "J/m³")]


@calculator(
    "cyclotron", CAT, "Charged particle in a magnetic field",
    [Field("q", "Charge", "charge", "1", "e"),
     Field("m", "Mass", "mass", "1", "m_p"),
     Field("v", "Speed (perpendicular to B)", "speed", "1e6", "m/s"),
     Field("B", "Magnetic field", "magnetic field", "1", "T")],
    formula="r = γmv/|q|B,   f_c = |q|B / 2πγm",
    tags=("mass spectrometer", "lorentz force", "larmor radius", "gyroradius"))
def cyclotron(q, m, v, B):
    if q == 0 or m <= 0 or B == 0:
        raise InputError("charge, mass and field must be non-zero")
    if not 0 <= v < K.c:
        raise InputError("speed must be below c")
    g = 1 / math.sqrt(1 - (v / K.c) ** 2)
    r = g * m * v / abs(q * B)
    f = abs(q * B) / (2 * math.pi * g * m)
    return [Result("Radius r", r, "m"), Result("Cyclotron frequency", f, "Hz"),
            Result("Period", 1 / f, "s"), Result("Force qvB", abs(q * v * B), "N"),
            Result("Kinetic energy", (g - 1) * m * K.c**2, "J"), Result("γ", g)]


@calculator(
    "em_wave", CAT, "Electromagnetic wave intensity & pressure",
    [Field("E0", "Peak electric field E₀ (V/m)", None, "", optional=True),
     Field("I", "Intensity (W/m²)", None, "1361", optional=True,
           help="Sunlight at Earth: ≈ 1361 W/m²")],
    formula="I = ½cε₀E₀²,   B₀ = E₀/c,   P_rad = I/c (absorbed) or 2I/c (reflected)",
    tags=("poynting", "radiation pressure", "laser", "light intensity"))
def em_wave(E0, I):
    if (E0 is None) == (I is None):
        raise InputError("fill in exactly one of E₀ or intensity")
    if E0 is None:
        if I < 0:
            raise InputError("intensity can't be negative")
        E0 = math.sqrt(2 * I / (K.c * K.eps0))
    I = 0.5 * K.c * K.eps0 * E0**2
    return [Result("Peak E₀", E0, "V/m"), Result("Peak B₀", E0 / K.c, "T"),
            Result("Intensity", I, "W/m²"), Result("RMS E", E0 / math.sqrt(2), "V/m"),
            Result("Energy density", I / K.c, "J/m³"),
            Result("Radiation pressure (absorbed)", I / K.c, "Pa"),
            Result("Radiation pressure (reflected)", 2 * I / K.c, "Pa")]


def _parse_list(text):
    vals = []
    for tok in text.replace(";", ",").replace("\n", ",").split(","):
        if tok.strip():
            vals.append(evaluate(tok))
    if not vals:
        raise InputError("enter at least one value")
    return vals


@calculator(
    "combine", CAT, "Series & parallel combinations",
    [Field("values", "Values (comma separated, same unit)", None, "100, 220, 330", kind="text")],
    formula="R_s = ΣRᵢ,  1/R_p = Σ1/Rᵢ  (capacitors: the other way round)",
    tags=("resistors", "capacitors", "inductors", "springs", "circuit"))
def combine(values):
    v = _parse_list(values)
    if any(x <= 0 for x in v):
        raise InputError("values must be positive")
    s = sum(v)
    p = 1 / sum(1 / x for x in v)
    return [Result("Resistors/inductors in series", s),
            Result("Resistors/inductors in parallel", p),
            Result("Capacitors/springs in series", p),
            Result("Capacitors/springs in parallel", s)]


@calculator(
    "hall", CAT, "Hall effect",
    [Field("I", "Current", "current", "1", "A"),
     Field("B", "Magnetic field", "magnetic field", "1", "T"),
     Field("n", "Carrier density", "number density", "8.47e28", "m⁻³"),
     Field("t", "Sample thickness (along B)", "length", "0.1", "mm"),
     Field("q", "Carrier charge", "charge", "-1", "e")],
    formula="V_H = IB / (nqt)",
    tags=("semiconductor", "carrier density", "sensor"))
def hall(I, B, n, t, q):
    if n <= 0 or t <= 0 or q == 0:
        raise InputError("density, thickness and charge must be non-zero")
    return [Result("Hall voltage V_H", I * B / (n * q * t), "V"),
            Result("Hall coefficient 1/nq", 1 / (n * q), "m³/C")]


@calculator(
    "skin_depth", CAT, "Skin depth in a conductor",
    [Field("rho", "Resistivity ρ (Ω·m)", None, "1.68e-8", help="Cu 1.68e-8, Al 2.65e-8, Fe 9.7e-8"),
     Field("f", "Frequency", "frequency", "50", "Hz"),
     Field("mur", "Relative permeability μᵣ", None, "1")],
    formula="δ = √(2ρ / ωμ)",
    tags=("ac", "eddy currents", "shielding"))
def skin_depth(rho, f, mur):
    if rho <= 0 or f <= 0 or mur <= 0:
        raise InputError("all inputs must be positive")
    return [Result("Skin depth δ", math.sqrt(2 * rho / (2 * math.pi * f * mur * K.mu0)), "m")]
