"""Quantum mechanics and early quantum physics."""

import math

from .. import constants as K
from ..registry import calculator, Field, Result, InputError

CAT = "Quantum Mechanics"


def photon_region(lam):
    nm = lam * 1e9
    for limit, name in [(0.01, "gamma ray"), (10, "X-ray"), (380, "ultraviolet"),
                        (750, "visible"), (1e6, "infrared"), (1e9, "microwave")]:
        if nm < limit:
            if name == "visible":
                return f"visible ({visible_color(nm)})"
            return name
    return "radio"


def visible_color(nm):
    for limit, name in [(450, "violet"), (485, "blue"), (500, "cyan"), (565, "green"),
                        (590, "yellow"), (625, "orange"), (750, "red")]:
        if nm < limit:
            return name
    return "red"


def relativistic_state(m, v=None, ke=None, p=None):
    """Given a mass and exactly one of v, KE, p return (gamma, beta, v, KE, p, E)."""
    given = [x is not None for x in (v, ke, p)]
    if sum(given) != 1:
        raise InputError("fill in exactly one of speed, kinetic energy or momentum")
    mc2 = m * K.c**2
    if v is not None:
        if not 0 <= v < K.c:
            raise InputError("speed must be between 0 and c")
        beta = v / K.c
        gamma = 1 / math.sqrt(1 - beta**2)
        ke = (gamma - 1) * mc2
        p = gamma * m * v
    elif ke is not None:
        if ke < 0:
            raise InputError("kinetic energy can't be negative")
        gamma = 1 + ke / mc2
        p = math.sqrt(ke**2 + 2 * ke * mc2) / K.c
        beta = math.sqrt(1 - 1 / gamma**2)
        v = beta * K.c
    else:
        if p < 0:
            raise InputError("momentum can't be negative")
        E = math.sqrt((p * K.c) ** 2 + mc2**2)
        gamma = E / mc2
        ke = E - mc2
        beta = p * K.c / E
        v = beta * K.c
    return gamma, beta, v, ke, p, gamma * mc2


# --------------------------------------------------------------------------

@calculator(
    "photon", CAT, "Photon properties",
    [Field("lam", "Wavelength λ", "length", "500", "nm", optional=True),
     Field("f", "Frequency f", "frequency", "", "THz", optional=True),
     Field("E", "Energy E", "energy", "", "eV", optional=True)],
    description="Fill in any ONE of wavelength, frequency or energy and get the rest.",
    formula="E = hf = hc/λ,   p = h/λ",
    tags=("light", "wavelength", "frequency", "spectrum", "photon energy"))
def photon(lam, f, E):
    given = [x is not None for x in (lam, f, E)]
    if sum(given) != 1:
        raise InputError("fill in exactly one of λ, f or E")
    if lam is not None:
        E = K.h * K.c / lam
    elif f is not None:
        E = K.h * f
    if E <= 0:
        raise InputError("value must be positive")
    lam = K.h * K.c / E
    f = E / K.h
    return [
        Result("Wavelength λ", lam, "m"),
        Result("Frequency f", f, "Hz"),
        Result("Angular frequency ω", 2 * math.pi * f, "rad/s"),
        Result("Energy E", E, "J"),
        Result("Momentum p", E / K.c, "kg·m/s"),
        Result("Wavenumber 1/λ", 1 / lam / 100, "cm⁻¹"),
        Result("Equivalent temperature E/k_B", E / K.k_B, "K"),
        Result("Region", photon_region(lam)),
    ]


@calculator(
    "photoelectric", CAT, "Photoelectric effect",
    [Field("lam", "Light wavelength λ", "length", "250", "nm"),
     Field("phi", "Work function φ", "energy", "4.7", "eV",
           help="Cs 2.1, Na 2.3, Al 4.1, Zn 4.3, Cu 4.7, Ag 4.7, Pt 5.6 eV (roughly)")],
    formula="K_max = hf − φ = eV_stop,   λ₀ = hc/φ",
    tags=("einstein", "stopping voltage", "work function", "threshold"))
def photoelectric(lam, phi):
    if lam <= 0 or phi <= 0:
        raise InputError("wavelength and work function must be positive")
    E = K.h * K.c / lam
    kmax = E - phi
    out = [Result("Photon energy", E, "J"),
           Result("Threshold wavelength λ₀", K.h * K.c / phi, "m"),
           Result("Threshold frequency f₀", phi / K.h, "Hz")]
    if kmax <= 0:
        out.append(Result("Electrons emitted?", "no, photon energy is below the work function"))
        return out
    v = relativistic_state(K.m_e, ke=kmax)[2]
    out += [Result("Electrons emitted?", "yes"),
            Result("Max kinetic energy K_max", kmax, "J"),
            Result("Stopping voltage", kmax / K.e, "V"),
            Result("Max electron speed", v, "m/s")]
    return out


@calculator(
    "debroglie", CAT, "de Broglie wavelength (any particle)",
    [Field("m", "Particle mass", "mass", "1", "m_e",
           help="Pick m_e, m_p, u... from the unit menu or type e.g. 4.0026 with unit u"),
     Field("v", "Speed v", "speed", "", "m/s", optional=True),
     Field("ke", "Kinetic energy K", "energy", "100", "eV", optional=True),
     Field("p", "Momentum p", "momentum", "", "kg·m/s", optional=True)],
    description="Fill exactly one of speed, kinetic energy or momentum. Uses full relativistic "
                "kinematics, and also shows the non-relativistic answer so you can see when it breaks down.",
    formula="λ = h/p,   p = √(K² + 2Kmc²)/c",
    tags=("electron", "proton", "neutron", "matter wave", "wavelength", "momentum"))
def debroglie(m, v, ke, p):
    if m <= 0:
        raise InputError("mass must be positive")
    gamma, beta, v, ke, p, _E = relativistic_state(m, v, ke, p)
    if p == 0:
        raise InputError("a particle at rest has infinite wavelength")
    lam = K.h / p
    lam_nr = K.h / math.sqrt(2 * m * ke) if ke > 0 else math.inf
    return [Result("Wavelength λ", lam, "m"),
            Result("Non-relativistic λ (h/√2mK)", lam_nr, "m"),
            Result("Wave number k = 2π/λ", 2 * math.pi / lam, "1/m"),
            Result("Speed v", v, "m/s"),
            Result("β = v/c", beta),
            Result("Lorentz factor γ", gamma),
            Result("Kinetic energy", ke, "J"),
            Result("Momentum", p, "kg·m/s")]


@calculator(
    "thermal_debroglie", CAT, "Thermal de Broglie wavelength",
    [Field("T", "Temperature", "temperature", "300", "K"),
     Field("m", "Particle mass", "mass", "1", "u")],
    formula="Λ = h / √(2π m k_B T)",
    description="Quantum effects matter in a gas once Λ is comparable to the spacing between particles.",
    tags=("quantum gas", "bec", "degeneracy"))
def thermal_debroglie(T, m):
    if T <= 0 or m <= 0:
        raise InputError("temperature and mass must be positive")
    Lam = K.h / math.sqrt(2 * math.pi * m * K.k_B * T)
    return [Result("Thermal wavelength Λ", Lam, "m"),
            Result("Density where nΛ³ = 1", 1 / Lam**3, "m⁻³"),
            Result("Mean kinetic energy (3/2)k_BT", 1.5 * K.k_B * T, "J")]


@calculator(
    "box1d", CAT, "Particle in a 1D box (infinite well)",
    [Field("L", "Box width L", "length", "1", "nm"),
     Field("m", "Particle mass", "mass", "1", "m_e"),
     Field("n1", "Level n (or upper level)", None, "2", kind="int"),
     Field("n2", "Lower level (for a transition)", None, "1", kind="int", optional=True)],
    formula="Eₙ = n²h² / (8mL²),   ψₙ = √(2/L) sin(nπx/L)",
    tags=("infinite square well", "energy levels", "quantum well", "conjugated"))
def box1d(L, m, n1, n2):
    if L <= 0 or m <= 0 or n1 < 1 or (n2 is not None and n2 < 1):
        raise InputError("L, m must be positive and n ≥ 1")
    E = lambda n: n**2 * K.h**2 / (8 * m * L**2)
    out = [Result(f"E_{n1}", E(n1), "J"),
           Result("Ground state E₁", E(1), "J"),
           Result(f"Nodes inside the box for n={n1}", n1 - 1),
           Result("⟨x⟩", L / 2, "m"),
           Result(f"Δx for n={n1}", L * math.sqrt(1 / 12 - 1 / (2 * (n1 * math.pi) ** 2)), "m"),
           Result(f"Δp for n={n1}", n1 * math.pi * K.hbar / L, "kg·m/s")]
    if n2 is not None and n2 != n1:
        dE = abs(E(n1) - E(n2))
        lam = K.h * K.c / dE
        out += [Result(f"ΔE ({n1}→{n2})", dE, "J"),
                Result("Photon wavelength", lam, "m"),
                Result("Region", photon_region(lam))]
    return out


@calculator(
    "box3d", CAT, "Particle in a 3D box",
    [Field("Lx", "Lx", "length", "1", "nm"), Field("Ly", "Ly", "length", "1", "nm"),
     Field("Lz", "Lz", "length", "1", "nm"), Field("m", "Particle mass", "mass", "1", "m_e"),
     Field("nx", "nx", None, "1", kind="int"), Field("ny", "ny", None, "1", kind="int"),
     Field("nz", "nz", None, "2", kind="int")],
    formula="E = (h²/8m)(nx²/Lx² + ny²/Ly² + nz²/Lz²)",
    tags=("degeneracy", "cubic box", "quantum dot"))
def box3d(Lx, Ly, Lz, m, nx, ny, nz):
    if min(Lx, Ly, Lz, m) <= 0 or min(nx, ny, nz) < 1:
        raise InputError("lengths and mass must be positive, quantum numbers ≥ 1")
    pref = K.h**2 / (8 * m)
    en = lambda a, b, c: pref * (a**2 / Lx**2 + b**2 / Ly**2 + c**2 / Lz**2)
    E = en(nx, ny, nz)
    nmax = max(nx, ny, nz) * 4 + 4
    same = [(a, b, c) for a in range(1, nmax) for b in range(1, nmax) for c in range(1, nmax)
            if abs(en(a, b, c) - E) <= 1e-9 * E]
    return [Result("Energy E", E, "J"),
            Result("Ground state E(1,1,1)", en(1, 1, 1), "J"),
            Result("Degeneracy", len(same)),
            Result("Degenerate states", ", ".join(f"({a},{b},{c})" for a, b, c in same[:12])
                   + (" …" if len(same) > 12 else ""))]


@calculator(
    "qho", CAT, "Quantum harmonic oscillator",
    [Field("m", "Mass", "mass", "1", "u"),
     Field("f", "Oscillator frequency f", "frequency", "8.66e13", "Hz",
           help="Default is roughly the HCl vibration"),
     Field("n", "Level n", None, "0", kind="int")],
    formula="Eₙ = ħω(n + ½),   ω = 2πf = √(k/m)",
    tags=("vibration", "zero point", "molecule", "spring", "hermite"))
def qho(m, f, n):
    if m <= 0 or f <= 0 or n < 0:
        raise InputError("mass and frequency must be positive, n ≥ 0")
    w = 2 * math.pi * f
    E = K.hbar * w * (n + 0.5)
    k = m * w**2
    x0 = math.sqrt(K.hbar / (m * w))
    return [Result(f"E_{n}", E, "J"),
            Result("Zero-point energy ħω/2", K.hbar * w / 2, "J"),
            Result("Level spacing ħω", K.hbar * w, "J"),
            Result("Photon λ for Δn = 1", K.c / f, "m"),
            Result("Spring constant k = mω²", k, "N/m"),
            Result("Length scale √(ħ/mω)", x0, "m"),
            Result("Classical turning point", math.sqrt(2 * E / k), "m"),
            Result("√⟨x²⟩", x0 * math.sqrt(n + 0.5), "m")]


@calculator(
    "barrier", CAT, "Tunneling through a rectangular barrier",
    [Field("E", "Particle energy E", "energy", "5", "eV"),
     Field("V0", "Barrier height V₀", "energy", "10", "eV"),
     Field("a", "Barrier width a", "length", "0.5", "nm"),
     Field("m", "Particle mass", "mass", "1", "m_e")],
    formula="E<V₀: T = [1 + V₀² sinh²(κa) / 4E(V₀−E)]⁻¹,  κ = √(2m(V₀−E))/ħ",
    description="Exact transmission coefficient for a square barrier, plus the usual "
                "thick-barrier estimate T ≈ 16(E/V₀)(1−E/V₀)e^(−2κa).",
    tags=("tunnelling", "transmission", "stm", "alpha decay", "potential barrier"))
def barrier(E, V0, a, m):
    if E <= 0 or V0 <= 0 or a <= 0 or m <= 0:
        raise InputError("all inputs must be positive")
    out = []
    if E < V0:
        kappa = math.sqrt(2 * m * (V0 - E)) / K.hbar
        ka = kappa * a
        if ka > 300:
            # sinh² ≈ e^{2κa}/4, write T in log form to avoid overflow
            logT = -(2 * ka + math.log(V0**2 / (16 * E * (V0 - E))))
            T = math.exp(logT)
        else:
            T = 1 / (1 + V0**2 * math.sinh(ka) ** 2 / (4 * E * (V0 - E)))
        approx = 16 * (E / V0) * (1 - E / V0) * math.exp(-2 * ka)
        out += [Result("Decay constant κ", kappa, "1/m"),
                Result("Penetration depth 1/κ", 1 / kappa, "m"),
                Result("κa", ka),
                Result("Thick-barrier estimate", approx)]
    elif E > V0:
        k2 = math.sqrt(2 * m * (E - V0)) / K.hbar
        T = 1 / (1 + V0**2 * math.sin(k2 * a) ** 2 / (4 * E * (E - V0)))
        out.append(Result("Wave number above barrier", k2, "1/m"))
    else:
        T = 1 / (1 + m * a**2 * V0 / (2 * K.hbar**2))
    return [Result("Transmission T", T), Result("Reflection R", 1 - T)] + out


@calculator(
    "step", CAT, "Potential step",
    [Field("E", "Particle energy E", "energy", "10", "eV"),
     Field("V0", "Step height V₀", "energy", "5", "eV"),
     Field("m", "Particle mass", "mass", "1", "m_e")],
    formula="E>V₀: R = ((k₁−k₂)/(k₁+k₂))²,  T = 1 − R",
    tags=("reflection", "transmission"))
def step(E, V0, m):
    if E <= 0 or m <= 0:
        raise InputError("energy and mass must be positive")
    k1 = math.sqrt(2 * m * E) / K.hbar
    if E > V0:
        k2 = math.sqrt(2 * m * (E - V0)) / K.hbar
        R = ((k1 - k2) / (k1 + k2)) ** 2
        return [Result("Reflection R", R), Result("Transmission T", 1 - R),
                Result("k₁", k1, "1/m"), Result("k₂", k2, "1/m")]
    kappa = math.sqrt(2 * m * (V0 - E)) / K.hbar
    return [Result("Reflection R", 1.0), Result("Transmission T", 0.0),
            Result("Penetration depth 1/κ", 1 / kappa, "m")]


@calculator(
    "uncertainty", CAT, "Heisenberg uncertainty",
    [Field("dx", "Position uncertainty Δx", "length", "0.1", "nm"),
     Field("m", "Particle mass", "mass", "1", "m_e"),
     Field("dt", "Lifetime / time window Δt", "time", "", "ns", optional=True)],
    formula="Δx Δp ≥ ħ/2,   ΔE Δt ≥ ħ/2",
    tags=("heisenberg", "confinement", "linewidth", "lifetime"))
def uncertainty(dx, m, dt):
    if dx <= 0 or m <= 0:
        raise InputError("Δx and mass must be positive")
    dp = K.hbar / (2 * dx)
    out = [Result("Minimum Δp", dp, "kg·m/s"),
           Result("Minimum Δv", dp / m, "m/s"),
           Result("Kinetic energy scale (Δp)²/2m", dp**2 / (2 * m), "J")]
    if dt:
        dE = K.hbar / (2 * dt)
        out += [Result("Minimum ΔE", dE, "J"),
                Result("Natural linewidth Δf = 1/(2πτ)", 1 / (2 * math.pi * dt), "Hz")]
    return out


@calculator(
    "compton", CAT, "Compton scattering",
    [Field("lam", "Incident wavelength λ", "length", "71", "pm"),
     Field("theta", "Scattering angle θ", "angle", "90", "deg"),
     Field("m", "Target mass", "mass", "1", "m_e")],
    formula="λ' − λ = (h/mc)(1 − cos θ)",
    tags=("x-ray", "scattering", "photon", "recoil"))
def compton(lam, theta, m):
    if lam <= 0 or m <= 0:
        raise InputError("wavelength and mass must be positive")
    lc = K.h / (m * K.c)
    lam2 = lam + lc * (1 - math.cos(theta))
    E1, E2 = K.h * K.c / lam, K.h * K.c / lam2
    phi = math.atan2(1, (1 + E1 / (m * K.c**2)) * math.tan(theta / 2)) if theta != 0 else math.pi / 2
    return [Result("Scattered wavelength λ'", lam2, "m"),
            Result("Shift Δλ", lam2 - lam, "m"),
            Result("Compton wavelength h/mc", lc, "m"),
            Result("Incident photon energy", E1, "J"),
            Result("Scattered photon energy", E2, "J"),
            Result("Recoil kinetic energy", E1 - E2, "J"),
            Result("Recoil angle φ", math.degrees(phi), "deg")]


@calculator(
    "blackbody", CAT, "Blackbody radiation",
    [Field("T", "Temperature", "temperature", "5778", "K"),
     Field("lam", "Wavelength for spectral radiance", "length", "500", "nm", optional=True)],
    formula="λ_max T = b,   M = σT⁴,   B_λ = (2hc²/λ⁵) / (e^{hc/λkT} − 1)",
    tags=("planck", "wien", "stefan boltzmann", "thermal radiation", "star", "cmb"))
def blackbody(T, lam):
    if T <= 0:
        raise InputError("temperature must be positive")
    out = [Result("Peak wavelength (Wien)", K.b_wien / T, "m"),
           Result("Peak frequency", 5.878925757e10 * T, "Hz"),
           Result("Radiant exitance σT⁴", K.sigma_SB * T**4, "W/m²"),
           Result("Mean photon energy ≈ 2.701 k_BT", 2.701178 * K.k_B * T, "J"),
           Result("Photon number density",
                  2 * 1.202056903 / math.pi**2 * (K.k_B * T / (K.hbar * K.c)) ** 3, "m⁻³")]
    if lam:
        x = K.h * K.c / (lam * K.k_B * T)
        B = 2 * K.h * K.c**2 / lam**5 / math.expm1(x) if x < 700 else 0.0
        out.append(Result("Spectral radiance B_λ", B, "W/(m²·sr·m)"))
    return out


@calculator(
    "fermi_gas", CAT, "Free electron (Fermi) gas",
    [Field("n", "Electron density", "number density", "8.47e28", "m⁻³",
           help="Cu 8.47e28, Al 18.1e28, Na 2.65e28, Ag 5.86e28 m⁻³"),
     Field("m", "Effective mass", "mass", "1", "m_e")],
    formula="k_F = (3π²n)^{1/3},   E_F = ħ²k_F²/2m",
    tags=("metal", "fermi energy", "solid state", "conduction"))
def fermi_gas(n, m):
    if n <= 0 or m <= 0:
        raise InputError("density and mass must be positive")
    kF = (3 * math.pi**2 * n) ** (1 / 3)
    EF = K.hbar**2 * kF**2 / (2 * m)
    return [Result("Fermi wave number k_F", kF, "1/m"),
            Result("Fermi energy E_F", EF, "J"),
            Result("Fermi temperature T_F", EF / K.k_B, "K"),
            Result("Fermi velocity v_F", K.hbar * kF / m, "m/s"),
            Result("Fermi wavelength 2π/k_F", 2 * math.pi / kF, "m"),
            Result("Mean energy per electron (3/5)E_F", 0.6 * EF, "J"),
            Result("Degeneracy pressure (2/5)nE_F", 0.4 * n * EF, "Pa")]


@calculator(
    "occupancy", CAT, "Fermi–Dirac / Bose–Einstein / Boltzmann occupancy",
    [Field("E", "State energy E", "energy", "0.1", "eV"),
     Field("mu", "Chemical potential μ", "energy", "0", "eV"),
     Field("T", "Temperature", "temperature", "300", "K")],
    formula="f = 1 / (e^{(E−μ)/kT} ± 1)   (+ fermions, − bosons, no ±1 classical)",
    tags=("statistics", "distribution", "fermion", "boson", "semiconductor"))
def occupancy(E, mu, T):
    if T <= 0:
        raise InputError("temperature must be positive")
    x = (E - mu) / (K.k_B * T)
    fd = 1 / (math.exp(min(x, 700)) + 1)
    mb = math.exp(-x) if x > -700 else math.inf
    be = 1 / math.expm1(x) if x > 0 else math.nan
    return [Result("(E − μ)/k_BT", x),
            Result("Fermi–Dirac", fd),
            Result("Bose–Einstein", be if x > 0 else "undefined (needs E > μ)"),
            Result("Maxwell–Boltzmann", mb)]
