"""Atomic physics: hydrogen-like atoms, spectra, angular momentum, magnetic resonance."""

import math

from .. import constants as K
from ..registry import calculator, Field, Result, InputError
from .quantum import photon_region

CAT = "Atomic Physics"

SERIES = {1: "Lyman", 2: "Balmer", 3: "Paschen", 4: "Brackett", 5: "Pfund", 6: "Humphreys"}


def reduced_mass(M):
    """Electron reduced mass with a nucleus of mass M (M = 0 means infinitely heavy)."""
    return K.m_e if not M else K.m_e * M / (K.m_e + M)


@calculator(
    "hydrogen_level", CAT, "Hydrogen-like atom (Bohr model)",
    [Field("Z", "Nuclear charge Z", None, "1", kind="int"),
     Field("n", "Level n", None, "1", kind="int"),
     Field("M", "Nucleus mass (0 = infinitely heavy)", "mass", "1", "m_p")],
    formula="Eₙ = −(μ/mₑ) Z² (13.606 eV) / n²,   rₙ = n² a₀ (mₑ/μ) / Z",
    description="Bohr-model energy, radius and speed for a one-electron ion, with the reduced-mass "
                "correction. Use M = 2.0141 u for deuterium, 4.0026 u for He⁺ and so on.",
    tags=("bohr radius", "energy level", "ionization", "rydberg", "hydrogen"))
def hydrogen_level(Z, n, M):
    if Z < 1 or n < 1 or M < 0:
        raise InputError("Z and n must be ≥ 1, mass ≥ 0")
    mu = reduced_mass(M)
    E = -(mu / K.m_e) * Z**2 * K.E_h / 2 / n**2
    r = n**2 * K.a0 * (K.m_e / mu) / Z
    v = Z * K.alpha * K.c / n
    return [Result(f"Energy E_{n}", E, "J"),
            Result("Ionization energy from this level", -E, "J"),
            Result("Orbit radius rₙ", r, "m"),
            Result("Electron speed vₙ", v, "m/s"),
            Result("vₙ/c", v / K.c),
            Result("Orbital period", 2 * math.pi * r / v, "s"),
            Result("Angular momentum nħ", n * K.hbar, "J·s"),
            Result("Reduced mass μ/mₑ", mu / K.m_e)]


@calculator(
    "rydberg", CAT, "Spectral line (Rydberg formula)",
    [Field("n_up", "Upper level n_upper", None, "3", kind="int"),
     Field("n_low", "Lower level n_lower", None, "2", kind="int"),
     Field("Z", "Nuclear charge Z", None, "1", kind="int"),
     Field("M", "Nucleus mass (0 = infinitely heavy)", "mass", "1", "m_p")],
    formula="1/λ = R_M Z² (1/n_lower² − 1/n_upper²),   R_M = R_∞ μ/mₑ",
    description="Emission (or absorption) line between two levels. This replaces the old "
                "'Atomic Transitions' tab and adds the reduced-mass correction, so H-alpha comes out "
                "at 656.47 nm (vacuum) instead of 656.1 nm.",
    tags=("balmer", "lyman", "paschen", "hydrogen spectrum", "transition", "emission line"))
def rydberg(n_up, n_low, Z, M):
    if min(n_up, n_low, Z) < 1 or M < 0:
        raise InputError("levels and Z must be ≥ 1")
    if n_up == n_low:
        raise InputError("the two levels are the same")
    if n_up < n_low:
        n_up, n_low = n_low, n_up
    RM = K.R_inf * reduced_mass(M) / K.m_e
    inv = RM * Z**2 * (1 / n_low**2 - 1 / n_up**2)
    lam = 1 / inv
    E = K.h * K.c * inv
    series = SERIES.get(n_low, f"n={n_low} series")
    greek = "αβγδεζηθ"
    idx = n_up - n_low - 1
    name = f"{series}-{greek[idx]}" if idx < len(greek) else series
    return [Result("Line", name),
            Result("Wavelength (vacuum)", lam, "m"),
            Result("Frequency", K.c * inv, "Hz"),
            Result("Photon energy", E, "J"),
            Result("Wavenumber", inv / 100, "cm⁻¹"),
            Result("Region", photon_region(lam)),
            Result(f"Series limit (n→∞ → {n_low})", 1 / (RM * Z**2 / n_low**2), "m")]


def _check_half_integer(x, name):
    if abs(2 * x - round(2 * x)) > 1e-9 or x < 0:
        raise InputError(f"{name} must be a non-negative integer or half-integer")


@calculator(
    "angular_momentum", CAT, "Angular momentum coupling & Zeeman effect",
    [Field("l", "Orbital l", None, "1"),
     Field("s", "Spin s", None, "0.5"),
     Field("j", "Total j", None, "1.5"),
     Field("B", "Magnetic field B", "magnetic field", "1", "T")],
    formula="g_J = 1 + [j(j+1) + s(s+1) − l(l+1)] / 2j(j+1),   ΔE = g_J μ_B B m_j",
    description="Magnitudes |L|, |S|, |J|, the Landé g-factor, and the anomalous Zeeman splitting. "
                "Uses the exact electron g-factor rather than 2.",
    tags=("lande", "spin orbit", "term symbol", "magnetic", "quantum numbers"))
def angular_momentum(l, s, j, B):
    for x, name in ((l, "l"), (s, "s"), (j, "j")):
        _check_half_integer(x, name)
    if abs(l - round(l)) > 1e-9:
        raise InputError("l must be a whole number")
    if not (abs(l - s) - 1e-9 <= j <= l + s + 1e-9) or abs((j - abs(l - s)) - round(j - abs(l - s))) > 1e-9:
        raise InputError(f"j must be one of |l−s| … l+s in integer steps ({abs(l - s)} … {l + s})")
    mag = lambda q: math.sqrt(q * (q + 1)) * K.hbar
    if j == 0:
        gJ = 0.0
    else:
        J2, L2, S2 = j * (j + 1), l * (l + 1), s * (s + 1)
        gJ = (J2 + L2 - S2) / (2 * J2) + K.g_e * (J2 - L2 + S2) / (2 * J2)
    split = gJ * K.mu_B * B
    letters = "SPDFGHIK"
    term = f"{int(2 * s + 1)}{letters[int(l)] if l < len(letters) else '?'}_{_frac(j)}"
    return [Result("Term symbol", term),
            Result("|L| = √(l(l+1)) ħ", mag(l), "J·s"),
            Result("|S|", mag(s), "J·s"),
            Result("|J|", mag(j), "J·s"),
            Result("Landé g_J", gJ),
            Result("Number of m_j sublevels", int(round(2 * j + 1))),
            Result("Splitting between adjacent m_j", split, "J"),
            Result("Splitting as frequency", split / K.h, "Hz"),
            Result("Total Zeeman spread", split * 2 * j, "J")]


def _frac(x):
    return str(int(x)) if abs(x - round(x)) < 1e-9 else f"{int(round(2 * x))}/2"


@calculator(
    "magnetic_resonance", CAT, "Magnetic resonance (ESR / NMR / Larmor)",
    [Field("particle", "Particle", None, "electron", kind="choice",
           choices=("electron", "proton", "neutron")),
     Field("B", "Magnetic field B", "magnetic field", "1.5", "T")],
    formula="hf = g μ B  (μ_B for electrons, μ_N for nucleons)",
    tags=("nmr", "mri", "esr", "epr", "spin flip", "larmor"))
def magnetic_resonance(particle, B):
    g, mu = {"electron": (K.g_e, K.mu_B), "proton": (K.g_p, K.mu_N),
             "neutron": (K.g_n_factor, K.mu_N)}[particle]
    dE = g * mu * B  # spin-½: the two levels m = ±½ are g·μ·B apart
    f = dE / K.h
    return [Result("Spin-flip energy ΔE", dE, "J"),
            Result("Resonance (Larmor) frequency", f, "Hz"),
            Result("Angular frequency", 2 * math.pi * f, "rad/s"),
            Result("Photon wavelength", K.c / f, "m"),
            Result("Population ratio at 300 K", math.exp(-dE / (K.k_B * 300)))]


@calculator(
    "bragg", CAT, "Bragg diffraction",
    [Field("d", "Lattice spacing d", "length", "0.282", "nm"),
     Field("lam", "Wavelength λ", "length", "0.154", "nm",
           help="Cu Kα X-rays are 0.15406 nm"),
     Field("n", "Order n", None, "1", kind="int")],
    formula="2d sin θ = nλ",
    tags=("x-ray", "crystal", "diffraction", "xrd", "electron diffraction"))
def bragg(d, lam, n):
    if d <= 0 or lam <= 0 or n < 1:
        raise InputError("d and λ must be positive, n ≥ 1")
    s = n * lam / (2 * d)
    out = [Result("Highest possible order", int(2 * d / lam))]
    if s > 1:
        return [Result("Bragg angle", "no reflection: nλ > 2d")] + out
    th = math.degrees(math.asin(s))
    return [Result("Bragg angle θ", th, "deg"), Result("Scattering angle 2θ", 2 * th, "deg")] + out
