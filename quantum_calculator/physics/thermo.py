"""Thermodynamics, kinetic theory and statistical mechanics."""

import math

from .. import constants as K
from ..registry import calculator, Field, Result, InputError

CAT = "Thermodynamics & Stat Mech"


@calculator(
    "temperature", CAT, "Temperature conversion",
    [Field("T", "Temperature", "temperature", "25", "°C")],
    formula="K = °C + 273.15,   °F = 9/5 °C + 32",
    tags=("celsius", "fahrenheit", "kelvin", "rankine", "convert"))
def temperature(T):
    if T < 0:
        raise InputError("that's below absolute zero")
    return [Result("Kelvin", T, "K"), Result("Celsius", T - 273.15, "°C"),
            Result("Fahrenheit", (T - 273.15) * 9 / 5 + 32, "°F"), Result("Rankine", T * 9 / 5, "°R"),
            Result("k_BT", K.k_B * T, "J")]


@calculator(
    "ideal_gas", CAT, "Ideal gas law (solve for any variable)",
    [Field("solve", "Solve for", None, "P", kind="choice", choices=("P", "V", "n", "T")),
     Field("P", "Pressure P", "pressure", "1", "atm"),
     Field("V", "Volume V", "volume", "22.4", "L"),
     Field("n", "Amount n (mol)", None, "1"),
     Field("T", "Temperature T", "temperature", "273.15", "K")],
    formula="PV = nRT",
    description="Pick the unknown; whatever is typed in that box is ignored.",
    tags=("gas", "pv=nrt", "moles", "stp"))
def ideal_gas(solve, P, V, n, T):
    if solve != "P" and P <= 0 or solve != "V" and V <= 0 or solve != "n" and n <= 0 or solve != "T" and T <= 0:
        raise InputError("the known quantities must be positive")
    if solve == "P":
        P = n * K.R * T / V
    elif solve == "V":
        V = n * K.R * T / P
    elif solve == "n":
        n = P * V / (K.R * T)
    else:
        T = P * V / (n * K.R)
    return [Result("Pressure", P, "Pa"), Result("…in atm", P / K.atm, "atm"),
            Result("Volume", V, "m³"), Result("…in litres", V * 1e3, "L"),
            Result("Amount", n, "mol"), Result("Molecules", n * K.N_A),
            Result("Temperature", T, "K"), Result("Number density", n * K.N_A / V, "m⁻³")]


@calculator(
    "kinetic_theory", CAT, "Molecular speeds & mean free path",
    [Field("T", "Temperature", "temperature", "300", "K"),
     Field("M", "Molar mass (g/mol)", None, "28", help="N₂ 28, O₂ 32, He 4, H₂ 2, air ≈ 29"),
     Field("P", "Pressure (for mean free path)", "pressure", "1", "atm", optional=True),
     Field("d", "Molecular diameter", "length", "0.37", "nm", optional=True)],
    formula="v_rms = √(3RT/M),   v̄ = √(8RT/πM),   v_p = √(2RT/M),   ℓ = k_BT / (√2 π d² P)",
    tags=("maxwell boltzmann", "rms speed", "gas", "collision"))
def kinetic_theory(T, M, P, d):
    if T <= 0 or M <= 0:
        raise InputError("T and M must be positive")
    Mkg = M / 1000
    vp, vbar, vrms = (math.sqrt(2 * K.R * T / Mkg), math.sqrt(8 * K.R * T / (math.pi * Mkg)),
                      math.sqrt(3 * K.R * T / Mkg))
    out = [Result("Most probable speed v_p", vp, "m/s"), Result("Mean speed v̄", vbar, "m/s"),
           Result("RMS speed", vrms, "m/s"), Result("Mean KE per molecule (3/2)k_BT", 1.5 * K.k_B * T, "J"),
           Result("Speed of sound (diatomic, γ = 1.4)", math.sqrt(1.4 * K.R * T / Mkg), "m/s")]
    if P and d:
        l = K.k_B * T / (math.sqrt(2) * math.pi * d**2 * P)
        out += [Result("Mean free path ℓ", l, "m"), Result("Collision rate v̄/ℓ", vbar / l, "Hz")]
    return out


@calculator(
    "process", CAT, "Ideal gas processes (work, heat, entropy)",
    [Field("process", "Process", None, "isothermal", kind="choice",
           choices=("isothermal", "adiabatic", "isobaric")),
     Field("n", "Amount n (mol)", None, "1"),
     Field("T1", "Initial temperature", "temperature", "300", "K"),
     Field("V1", "Initial volume", "volume", "10", "L"),
     Field("V2", "Final volume", "volume", "20", "L"),
     Field("gamma", "γ = Cp/Cv", None, "5/3", help="monatomic 5/3, diatomic 7/5")],
    formula="isothermal W = nRT ln(V₂/V₁) · adiabatic PV^γ = const · isobaric W = PΔV",
    tags=("first law", "work done", "entropy change", "heat engine", "adiabat"))
def process(process, n, T1, V1, V2, gamma):
    if min(n, T1, V1, V2) <= 0 or gamma <= 1:
        raise InputError("inputs must be positive and γ > 1")
    P1 = n * K.R * T1 / V1
    Cv = K.R / (gamma - 1)
    Cp = Cv + K.R
    if process == "isothermal":
        T2, P2 = T1, P1 * V1 / V2
        W = n * K.R * T1 * math.log(V2 / V1)
        dU, Q, dS = 0.0, W, n * K.R * math.log(V2 / V1)
    elif process == "adiabatic":
        P2 = P1 * (V1 / V2) ** gamma
        T2 = T1 * (V1 / V2) ** (gamma - 1)
        W = (P1 * V1 - P2 * V2) / (gamma - 1)
        dU, Q, dS = -W, 0.0, 0.0
    else:
        P2, T2 = P1, T1 * V2 / V1
        W = P1 * (V2 - V1)
        dU = n * Cv * (T2 - T1)
        Q = n * Cp * (T2 - T1)
        dS = n * Cp * math.log(T2 / T1)
    return [Result("Initial pressure", P1, "Pa"), Result("Final pressure", P2, "Pa"),
            Result("Final temperature", T2, "K"), Result("Work done BY gas W", W, "J"),
            Result("Heat added Q", Q, "J"), Result("ΔU", dU, "J"), Result("Entropy change ΔS", dS, "J/K")]


@calculator(
    "carnot", CAT, "Carnot engine, refrigerator & heat pump",
    [Field("Th", "Hot reservoir", "temperature", "500", "K"),
     Field("Tc", "Cold reservoir", "temperature", "300", "K"),
     Field("Qh", "Heat taken from hot side (optional)", "energy", "", "J", optional=True)],
    formula="η = 1 − T_c/T_h,   COP_fridge = T_c/(T_h − T_c),   COP_hp = T_h/(T_h − T_c)",
    tags=("efficiency", "second law", "heat engine", "cop"))
def carnot(Th, Tc, Qh):
    if Tc <= 0 or Th <= Tc:
        raise InputError("need 0 < T_c < T_h")
    eta = 1 - Tc / Th
    out = [Result("Max efficiency η", f"{eta * 100:.4g} %"),
           Result("Refrigerator COP", Tc / (Th - Tc)),
           Result("Heat pump COP", Th / (Th - Tc))]
    if Qh:
        out += [Result("Max work out", eta * Qh, "J"), Result("Heat dumped to cold side", (1 - eta) * Qh, "J")]
    return out


@calculator(
    "calorimetry", CAT, "Calorimetry: final temperature of a mixture",
    [Field("m1", "Mass 1", "mass", "0.2", "kg"), Field("c1", "Specific heat 1 (J/kg·K)", None, "4186"),
     Field("T1", "Temperature 1", "temperature", "80", "°C"),
     Field("m2", "Mass 2", "mass", "0.3", "kg"), Field("c2", "Specific heat 2 (J/kg·K)", None, "4186"),
     Field("T2", "Temperature 2", "temperature", "20", "°C")],
    formula="T_f = ΣmᵢcᵢTᵢ / Σmᵢcᵢ",
    description="Assumes no phase changes and no heat loss. Water 4186, Al 900, Cu 385, Fe 450 J/kg·K.",
    tags=("specific heat", "thermal equilibrium", "heat capacity"))
def calorimetry(m1, c1, T1, m2, c2, T2):
    C1, C2 = m1 * c1, m2 * c2
    if C1 <= 0 or C2 <= 0:
        raise InputError("masses and specific heats must be positive")
    Tf = (C1 * T1 + C2 * T2) / (C1 + C2)
    return [Result("Final temperature", Tf, "K"), Result("…in °C", Tf - 273.15, "°C"),
            Result("Heat transferred", abs(C1 * (Tf - T1)), "J"),
            Result("Total entropy change", C1 * math.log(Tf / T1) + C2 * math.log(Tf / T2), "J/K")]


@calculator(
    "radiation", CAT, "Thermal radiation (Stefan–Boltzmann)",
    [Field("eps", "Emissivity ε", None, "0.97"),
     Field("A", "Surface area", "area", "1.8", "m²"),
     Field("T", "Surface temperature", "temperature", "34", "°C"),
     Field("Tenv", "Surroundings temperature", "temperature", "20", "°C")],
    formula="P = εσA(T⁴ − T_env⁴)",
    tags=("heat loss", "emission", "blackbody", "body temperature"))
def radiation(eps, A, T, Tenv):
    if not 0 <= eps <= 1 or A <= 0:
        raise InputError("ε must be 0–1 and A positive")
    Pe = eps * K.sigma_SB * A * T**4
    return [Result("Power emitted", Pe, "W"),
            Result("Net power lost", eps * K.sigma_SB * A * (T**4 - Tenv**4), "W"),
            Result("Wien peak wavelength", K.b_wien / T, "m")]


@calculator(
    "boltzmann", CAT, "Boltzmann factor & two-level populations",
    [Field("dE", "Energy gap ΔE", "energy", "0.025", "eV"),
     Field("T", "Temperature", "temperature", "300", "K"),
     Field("g1", "Lower degeneracy g₁", None, "1"),
     Field("g2", "Upper degeneracy g₂", None, "1")],
    formula="N₂/N₁ = (g₂/g₁) e^{−ΔE/k_BT}",
    tags=("population", "partition function", "two level system", "laser", "thermal excitation"))
def boltzmann(dE, T, g1, g2):
    if T <= 0 or g1 <= 0 or g2 <= 0:
        raise InputError("T and degeneracies must be positive")
    x = dE / (K.k_B * T)
    r = g2 / g1 * math.exp(-x)
    Z = g1 + g2 * math.exp(-x)
    U = g2 * dE * math.exp(-x) / Z
    Cv = K.k_B * x**2 * (g2 / g1) * math.exp(-x) / (1 + (g2 / g1) * math.exp(-x)) ** 2
    return [Result("ΔE / k_BT", x), Result("N₂/N₁", r), Result("Fraction in upper level", r / (1 + r)),
            Result("Partition function Z (ground = 0)", Z), Result("Mean energy per particle", U, "J"),
            Result("Heat capacity per particle (Schottky)", Cv, "J/K")]


def _debye_integral(xD, steps=2000):
    """∫₀^xD x⁴eˣ/(eˣ−1)² dx by Simpson's rule."""
    if xD <= 0:
        return 0.0
    f = lambda x: x**2 if x < 1e-6 else x**4 * math.exp(x) / math.expm1(x) ** 2 if x < 700 else 0.0
    h = xD / steps
    s = f(0) + f(xD)
    for i in range(1, steps):
        s += (4 if i % 2 else 2) * f(i * h)
    return s * h / 3


def debye_cv(T, theta):
    """Molar heat capacity in the Debye model, J/(mol K)."""
    xD = theta / T
    return 9 * K.R * (T / theta) ** 3 * _debye_integral(xD)


def einstein_cv(T, theta):
    x = theta / T
    if x > 700:
        return 0.0
    return 3 * K.R * x**2 * math.exp(x) / math.expm1(x) ** 2


@calculator(
    "heat_capacity", CAT, "Heat capacity of solids (Einstein & Debye)",
    [Field("T", "Temperature", "temperature", "100", "K"),
     Field("theta", "Debye/Einstein temperature θ", "temperature", "343", "K",
           help="θ_D: Cu 343, Al 428, Pb 105, diamond 2230 K")],
    formula="C_D = 9R (T/θ)³ ∫₀^{θ/T} x⁴eˣ/(eˣ−1)² dx",
    tags=("phonons", "solid state", "dulong petit", "specific heat", "debye model", "einstein model"))
def heat_capacity(T, theta):
    if T <= 0 or theta <= 0:
        raise InputError("temperatures must be positive")
    cd, ce = debye_cv(T, theta), einstein_cv(T, theta)
    return [Result("Debye molar C_V", cd, "J/(mol·K)"), Result("Einstein molar C_V", ce, "J/(mol·K)"),
            Result("Dulong–Petit 3R", 3 * K.R, "J/(mol·K)"), Result("Debye C_V / 3R", cd / (3 * K.R)),
            Result("Low-T Debye T³ law", 12 * math.pi**4 / 5 * K.R * (T / theta) ** 3, "J/(mol·K)")]
