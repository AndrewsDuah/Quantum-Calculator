"""Special and (a little) general relativity."""

import math

from .. import constants as K
from ..registry import calculator, Field, Result, InputError
from .quantum import relativistic_state

CAT = "Relativity"


def _beta(v):
    if not -K.c < v < K.c:
        raise InputError("speed must be less than c")
    return v / K.c


@calculator(
    "lorentz", CAT, "Time dilation & length contraction",
    [Field("v", "Relative speed v", "speed", "0.8", "c"),
     Field("t0", "Proper time Δt₀", "time", "1", "s"),
     Field("L0", "Proper length L₀", "length", "1", "m")],
    formula="γ = 1/√(1 − v²/c²),   Δt = γΔt₀,   L = L₀/γ",
    tags=("gamma", "lorentz factor", "muon", "twin paradox", "special relativity"))
def lorentz(v, t0, L0):
    b = _beta(v)
    g = 1 / math.sqrt(1 - b**2)
    return [Result("β = v/c", b),
            Result("Lorentz factor γ", g),
            Result("Dilated time Δt", g * t0, "s"),
            Result("Contracted length L", L0 / g, "m"),
            Result("Rapidity φ = artanh β", math.atanh(b)),
            Result("Distance covered in Δt (lab)", v * g * t0, "m")]


@calculator(
    "rel_energy", CAT, "Relativistic energy & momentum",
    [Field("m", "Rest mass", "mass", "1", "m_p"),
     Field("v", "Speed v", "speed", "", "c", optional=True),
     Field("ke", "Kinetic energy K", "energy", "1", "GeV", optional=True),
     Field("p", "Momentum p", "momentum", "", "GeV/c", optional=True)],
    formula="E² = (pc)² + (mc²)²,   E = γmc²,   K = (γ−1)mc²",
    description="Fill exactly one of speed, kinetic energy, or momentum.",
    tags=("four momentum", "rest energy", "particle physics", "kinematics"))
def rel_energy(m, v, ke, p):
    if m <= 0:
        raise InputError("mass must be positive")
    g, b, v, ke, p, E = relativistic_state(m, v, ke, p)
    mc2 = m * K.c**2
    MeV = 1e6 * K.eV
    return [Result("γ", g), Result("β", b), Result("Speed", v, "m/s"),
            Result("Rest energy mc²", mc2 / MeV, "MeV"),
            Result("Total energy E", E / MeV, "MeV"),
            Result("Kinetic energy K", ke / MeV, "MeV"),
            Result("Momentum pc", p * K.c / MeV, "MeV"),
            Result("Momentum p", p, "kg·m/s"),
            Result("Newtonian K = ½mv² (for comparison)", 0.5 * m * v**2 / MeV, "MeV")]


@calculator(
    "velocity_addition", CAT, "Relativistic velocity addition",
    [Field("u", "Speed of object in frame S'", "speed", "0.6", "c"),
     Field("v", "Speed of S' relative to S", "speed", "0.6", "c")],
    formula="u = (u' + v) / (1 + u'v/c²)",
    tags=("frames", "galilean"))
def velocity_addition(u, v):
    _beta(u), _beta(v)
    w = (u + v) / (1 + u * v / K.c**2)
    return [Result("Speed in S", w, "m/s"), Result("…as fraction of c", w / K.c),
            Result("Galilean answer u'+v (wrong)", (u + v) / K.c, "c")]


@calculator(
    "rel_doppler", CAT, "Relativistic Doppler shift & redshift",
    [Field("v", "Source speed", "speed", "0.1", "c"),
     Field("direction", "Motion", None, "receding", kind="choice", choices=("receding", "approaching")),
     Field("lam0", "Emitted wavelength", "length", "656.3", "nm", optional=True)],
    formula="λ_obs/λ_emit = √[(1+β)/(1−β)]  (receding)",
    tags=("redshift", "blueshift", "cosmology", "galaxy", "hubble"))
def rel_doppler(v, direction, lam0):
    b = abs(_beta(v))
    if direction == "approaching":
        b = -b
    ratio = math.sqrt((1 + b) / (1 - b))
    out = [Result("λ_obs / λ_emit", ratio), Result("Redshift z", ratio - 1),
           Result("f_obs / f_emit", 1 / ratio),
           Result("Low-speed estimate z ≈ β", b)]
    if lam0:
        out.insert(0, Result("Observed wavelength", lam0 * ratio, "m"))
    return out


@calculator(
    "lorentz_transform", CAT, "Lorentz transformation of an event",
    [Field("t", "Event time t in S", "time", "1", "µs"),
     Field("x", "Event position x in S", "length", "100", "m"),
     Field("v", "Velocity of S' along x", "speed", "0.6", "c")],
    formula="t' = γ(t − vx/c²),   x' = γ(x − vt)",
    tags=("spacetime", "interval", "simultaneity", "minkowski"))
def lorentz_transform(t, x, v):
    b = _beta(v)
    g = 1 / math.sqrt(1 - b**2)
    tp = g * (t - v * x / K.c**2)
    xp = g * (x - v * t)
    s2 = (K.c * t) ** 2 - x**2
    kind = "time-like" if s2 > 0 else "space-like" if s2 < 0 else "light-like"
    return [Result("t'", tp, "s"), Result("x'", xp, "m"), Result("γ", g),
            Result("Interval s² = (ct)² − x²", s2, "m²"),
            Result("Separation from origin", kind)]


@calculator(
    "threshold", CAT, "Threshold energy (fixed target)",
    [Field("m_beam", "Beam particle mass", "mass", "938.272", "MeV/c²"),
     Field("m_target", "Target mass", "mass", "938.272", "MeV/c²"),
     Field("m_final", "Sum of final-state masses", "mass", "4*938.272", "MeV/c²",
           help="p + p → p + p + p + p̄ by default")],
    formula="K_th = [(Σm_f)² − (m_b + m_t)²] c² / 2m_t",
    tags=("particle physics", "antiproton", "pair production", "invariant mass", "collider"))
def threshold(m_beam, m_target, m_final):
    if min(m_beam, m_target) < 0 or m_target == 0 or m_final <= 0:
        raise InputError("masses must be positive (target mass > 0)")
    MeV = 1e6 * K.eV
    Kth = (m_final**2 - (m_beam + m_target) ** 2) * K.c**2 / (2 * m_target)
    Ecm = m_final * K.c**2
    if Kth <= 0:
        return [Result("Threshold", "none: the reaction is allowed at rest (exothermic)")]
    return [Result("Threshold kinetic energy", Kth / MeV, "MeV"),
            Result("Beam total energy", (Kth + m_beam * K.c**2) / MeV, "MeV"),
            Result("CM energy needed √s", Ecm / MeV, "MeV"),
            Result("Collider (head-on, equal beams) energy per beam", Ecm / 2 / MeV, "MeV")]


@calculator(
    "gravity_gr", CAT, "Gravitational time dilation & Schwarzschild radius",
    [Field("M", "Mass", "mass", "1", "M_sun"),
     Field("r", "Distance from centre", "length", "6.957e8", "m")],
    formula="r_s = 2GM/c²,   dτ/dt = √(1 − r_s/r)",
    tags=("black hole", "general relativity", "gps", "redshift", "escape velocity"))
def gravity_gr(M, r):
    if M <= 0 or r <= 0:
        raise InputError("mass and radius must be positive")
    rs = 2 * K.G * M / K.c**2
    out = [Result("Schwarzschild radius", rs, "m")]
    if r <= rs:
        return out + [Result("Note", "r is inside the event horizon")]
    f = math.sqrt(1 - rs / r)
    return out + [Result("Clock rate dτ/dt", f),
                  Result("Seconds lost per year vs far away", (1 - f) * 365.25 * 86400, "s"),
                  Result("Gravitational redshift z", 1 / f - 1),
                  Result("Escape speed", math.sqrt(2 * K.G * M / r), "m/s"),
                  Result("Surface gravity GM/r²", K.G * M / r**2, "m/s²")]
