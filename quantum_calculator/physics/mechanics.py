"""Classical mechanics and gravitation."""

import math

from .. import constants as K
from ..registry import calculator, Field, Result, InputError

CAT = "Classical Mechanics"


@calculator(
    "projectile", CAT, "Projectile motion (no air resistance)",
    [Field("v0", "Launch speed", "speed", "20", "m/s"),
     Field("theta", "Launch angle", "angle", "45", "deg"),
     Field("h0", "Launch height", "length", "0", "m"),
     Field("g", "Gravity g", "acceleration", "9.81", "m/s²")],
    formula="y = h₀ + v₀ sinθ t − ½gt²,   x = v₀ cosθ t",
    tags=("kinematics", "range", "trajectory", "max height"))
def projectile(v0, theta, h0, g):
    if v0 < 0 or g <= 0 or h0 < 0:
        raise InputError("speed and height must be ≥ 0 and g > 0")
    vx, vy = v0 * math.cos(theta), v0 * math.sin(theta)
    t = (vy + math.sqrt(vy**2 + 2 * g * h0)) / g
    return [Result("Time of flight", t, "s"), Result("Range", vx * t, "m"),
            Result("Maximum height", h0 + vy**2 / (2 * g) if vy > 0 else h0, "m"),
            Result("Time to apex", max(vy, 0) / g, "s"),
            Result("Impact speed", math.hypot(vx, vy - g * t), "m/s"),
            Result("Impact angle below horizontal", math.degrees(math.atan2(g * t - vy, vx)), "deg")]


def agm(a, b):
    while abs(a - b) > 1e-15 * a:
        a, b = (a + b) / 2, math.sqrt(a * b)
    return a


@calculator(
    "pendulum", CAT, "Simple pendulum (exact period)",
    [Field("L", "Length", "length", "1", "m"),
     Field("theta0", "Amplitude", "angle", "30", "deg"),
     Field("g", "Gravity g", "acceleration", "9.81", "m/s²")],
    formula="T = 2π√(L/g) / AGM(1, cos(θ₀/2))",
    description="Uses the arithmetic–geometric mean, which gives the exact large-amplitude period "
                "(no small-angle approximation).",
    tags=("period", "oscillation", "elliptic integral", "shm"))
def pendulum(L, theta0, g):
    if L <= 0 or g <= 0:
        raise InputError("L and g must be positive")
    if not 0 < abs(theta0) < math.pi:
        raise InputError("amplitude must be between 0 and 180°")
    T0 = 2 * math.pi * math.sqrt(L / g)
    T = T0 / agm(1, math.cos(theta0 / 2))
    return [Result("Exact period", T, "s"), Result("Small-angle period 2π√(L/g)", T0, "s"),
            Result("Correction", f"{(T / T0 - 1) * 100:.4g} %"), Result("Frequency", 1 / T, "Hz"),
            Result("Max speed", math.sqrt(2 * g * L * (1 - math.cos(theta0))), "m/s")]


@calculator(
    "oscillator", CAT, "Damped & driven harmonic oscillator",
    [Field("m", "Mass", "mass", "1", "kg"), Field("k", "Spring constant k (N/m)", None, "100"),
     Field("b", "Damping coefficient b (kg/s)", None, "2"),
     Field("F0", "Driving force amplitude", "force", "", "N", optional=True),
     Field("fd", "Driving frequency", "frequency", "", "Hz", optional=True)],
    formula="m ẍ + b ẋ + kx = F₀ cos ωt",
    tags=("shm", "spring", "resonance", "quality factor", "damping"))
def oscillator(m, k, b, F0, fd):
    if m <= 0 or k <= 0 or b < 0:
        raise InputError("m, k must be positive and b ≥ 0")
    w0 = math.sqrt(k / m)
    gam = b / m
    zeta = b / (2 * math.sqrt(m * k))
    out = [Result("Natural frequency f₀", w0 / (2 * math.pi), "Hz"), Result("ω₀", w0, "rad/s"),
           Result("Damping ratio ζ", zeta), Result("Quality factor Q", w0 / gam if gam else math.inf),
           Result("Period (undamped)", 2 * math.pi / w0, "s")]
    if zeta < 1:
        wd = math.sqrt(w0**2 - (gam / 2) ** 2)
        out += [Result("Regime", "underdamped"), Result("Damped frequency", wd / (2 * math.pi), "Hz"),
                Result("Amplitude decay time 2m/b", 2 * m / b if b else math.inf, "s")]
    else:
        out.append(Result("Regime", "critically damped" if zeta == 1 else "overdamped"))
    if F0 and fd:
        w = 2 * math.pi * fd
        A = F0 / math.sqrt((k - m * w**2) ** 2 + (b * w) ** 2)
        out += [Result("Steady-state amplitude", A, "m"),
                Result("Phase lag", math.degrees(math.atan2(b * w, k - m * w**2)), "deg"),
                Result("Average power absorbed", 0.5 * b * (w * A) ** 2, "W")]
    if zeta < 1 / math.sqrt(2):
        out.append(Result("Amplitude resonance at", math.sqrt(w0**2 - gam**2 / 2) / (2 * math.pi), "Hz"))
    return out


@calculator(
    "orbit", CAT, "Circular orbits & escape speed",
    [Field("M", "Central mass", "mass", "1", "M_earth"),
     Field("r", "Orbit radius (from centre)", "length", "6771", "km"),
     Field("m", "Satellite mass (optional)", "mass", "", "kg", optional=True)],
    formula="v = √(GM/r),   T = 2π√(r³/GM),   v_esc = √(2GM/r)",
    tags=("kepler", "satellite", "gravity", "iss", "geostationary", "planet"))
def orbit(M, r, m):
    if M <= 0 or r <= 0:
        raise InputError("mass and radius must be positive")
    mu = K.G * M
    v = math.sqrt(mu / r)
    T = 2 * math.pi * math.sqrt(r**3 / mu)
    out = [Result("Orbital speed", v, "m/s"), Result("Period", T, "s"),
           Result("Period in minutes", T / 60, "min"), Result("Escape speed", math.sqrt(2) * v, "m/s"),
           Result("Gravitational acceleration", mu / r**2, "m/s²")]
    if m:
        out += [Result("Total orbital energy", -mu * m / (2 * r), "J"),
                Result("Angular momentum", m * v * r, "kg·m²/s")]
    return out


@calculator(
    "kepler", CAT, "Kepler's third law (elliptical orbits)",
    [Field("M", "Central mass", "mass", "1", "M_sun"),
     Field("a", "Semi-major axis", "length", "1", "AU"),
     Field("e", "Eccentricity", None, "0.0167")],
    formula="T² = 4π²a³ / GM,   r_peri = a(1−e),   v² = GM(2/r − 1/a)",
    tags=("ellipse", "planet", "comet", "perihelion", "aphelion", "vis-viva"))
def kepler(M, a, e):
    if M <= 0 or a <= 0 or not 0 <= e < 1:
        raise InputError("M, a positive and 0 ≤ e < 1")
    mu = K.G * M
    T = 2 * math.pi * math.sqrt(a**3 / mu)
    rp, ra = a * (1 - e), a * (1 + e)
    return [Result("Period", T, "s"), Result("Period in years", T / (365.25 * 86400), "yr"),
            Result("Periapsis distance", rp, "m"), Result("Apoapsis distance", ra, "m"),
            Result("Speed at periapsis", math.sqrt(mu * (2 / rp - 1 / a)), "m/s"),
            Result("Speed at apoapsis", math.sqrt(mu * (2 / ra - 1 / a)), "m/s")]


@calculator(
    "collision", CAT, "1D collisions",
    [Field("m1", "Mass 1", "mass", "2", "kg"), Field("u1", "Velocity 1", "speed", "3", "m/s"),
     Field("m2", "Mass 2", "mass", "1", "kg"), Field("u2", "Velocity 2", "speed", "-1", "m/s"),
     Field("e", "Coefficient of restitution (1 elastic, 0 sticks)", None, "1")],
    formula="v₁ = [m₁u₁ + m₂u₂ + m₂e(u₂ − u₁)] / (m₁ + m₂)",
    tags=("momentum", "elastic", "inelastic", "conservation"))
def collision(m1, u1, m2, u2, e):
    if m1 <= 0 or m2 <= 0 or not 0 <= e <= 1:
        raise InputError("masses positive, 0 ≤ e ≤ 1")
    M = m1 + m2
    v1 = (m1 * u1 + m2 * u2 + m2 * e * (u2 - u1)) / M
    v2 = (m1 * u1 + m2 * u2 + m1 * e * (u1 - u2)) / M
    KEi = 0.5 * m1 * u1**2 + 0.5 * m2 * u2**2
    KEf = 0.5 * m1 * v1**2 + 0.5 * m2 * v2**2
    if abs(KEi - KEf) < 1e-12 * max(KEi, 1e-300):
        KEf = KEi
    return [Result("Final velocity 1", v1, "m/s"), Result("Final velocity 2", v2, "m/s"),
            Result("Total momentum", m1 * u1 + m2 * u2, "kg·m/s"),
            Result("Kinetic energy lost", KEi - KEf, "J"),
            Result("Centre-of-mass velocity", (m1 * u1 + m2 * u2) / M, "m/s")]


@calculator(
    "rotation", CAT, "Moments of inertia & rolling",
    [Field("shape", "Shape", None, "solid sphere", kind="choice",
           choices=("solid sphere", "hollow sphere", "solid cylinder", "hoop / thin ring",
                    "rod about centre", "rod about end")),
     Field("M", "Mass", "mass", "1", "kg"),
     Field("R", "Radius (or rod length)", "length", "10", "cm"),
     Field("h", "Height of incline (rolling, optional)", "length", "", "m", optional=True)],
    formula="I = βMR²,   rolling: v = √(2gh / (1 + β))",
    tags=("rotational inertia", "rolling", "angular momentum", "rigid body"))
def rotation(shape, M, R, h):
    beta = {"solid sphere": 2 / 5, "hollow sphere": 2 / 3, "solid cylinder": 1 / 2,
            "hoop / thin ring": 1.0, "rod about centre": 1 / 12, "rod about end": 1 / 3}[shape]
    if M <= 0 or R <= 0:
        raise InputError("mass and size must be positive")
    out = [Result("Moment of inertia", beta * M * R**2, "kg·m²"), Result("I / MR²", beta)]
    if h and "rod" not in shape:
        out.append(Result("Speed at bottom when rolling", math.sqrt(2 * K.g_n * h / (1 + beta)), "m/s"))
    return out
