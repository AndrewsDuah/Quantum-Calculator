"""Optics and waves."""

import math

from .. import constants as K
from ..registry import calculator, Field, Result, InputError

CAT = "Optics & Waves"


@calculator(
    "thin_lens", CAT, "Thin lens / mirror",
    [Field("f", "Focal length f (negative = diverging)", "length", "10", "cm"),
     Field("do", "Object distance", "length", "30", "cm"),
     Field("h", "Object height (optional)", "length", "", "cm", optional=True)],
    formula="1/f = 1/d_o + 1/d_i,   m = −d_i/d_o",
    description="Real-is-positive sign convention: a positive image distance means a real image "
                "on the far side of a lens (or in front of a mirror).",
    tags=("magnification", "image", "converging", "diverging", "mirror", "geometric optics"))
def thin_lens(f, do, h):
    if f == 0 or do <= 0:
        raise InputError("f must be non-zero and the object distance positive")
    if abs(do - f) < 1e-15:
        return [Result("Image", "at infinity (object at the focal point)")]
    di = 1 / (1 / f - 1 / do)
    m = -di / do
    out = [Result("Image distance d_i", di, "m"),
           Result("Magnification m", m),
           Result("Image", ("real" if di > 0 else "virtual") + ", " + ("inverted" if m < 0 else "upright")
                  + ", " + ("enlarged" if abs(m) > 1 else "reduced" if abs(m) < 1 else "same size")),
           Result("Optical power", 1 / f, "dioptres")]
    if h:
        out.append(Result("Image height", m * h, "m"))
    return out


@calculator(
    "snell", CAT, "Refraction: Snell's law & Fresnel",
    [Field("n1", "n₁ (incident side)", None, "1.0"),
     Field("n2", "n₂", None, "1.5"),
     Field("theta1", "Angle of incidence θ₁", "angle", "30", "deg")],
    formula="n₁ sin θ₁ = n₂ sin θ₂,   tan θ_B = n₂/n₁",
    tags=("refraction", "critical angle", "total internal reflection", "brewster", "fresnel", "index"))
def snell(n1, n2, theta1):
    if n1 <= 0 or n2 <= 0:
        raise InputError("indices must be positive")
    out = [Result("Brewster angle", math.degrees(math.atan(n2 / n1)), "deg")]
    if n1 > n2:
        out.append(Result("Critical angle", math.degrees(math.asin(n2 / n1)), "deg"))
    s = n1 * math.sin(theta1) / n2
    if abs(s) > 1:
        return [Result("Refracted angle", "total internal reflection"),
                Result("Reflectance", 1.0)] + out
    t2 = math.asin(s)
    c1, c2 = math.cos(theta1), math.cos(t2)
    rs = ((n1 * c1 - n2 * c2) / (n1 * c1 + n2 * c2)) ** 2
    rp = ((n1 * c2 - n2 * c1) / (n1 * c2 + n2 * c1)) ** 2
    return [Result("Refracted angle θ₂", math.degrees(t2), "deg"),
            Result("Reflectance R_s (⊥)", rs), Result("Reflectance R_p (∥)", rp),
            Result("Unpolarized reflectance", (rs + rp) / 2),
            Result("Speed in medium 2", K.c / n2, "m/s")] + out


@calculator(
    "slits", CAT, "Double slit & single slit",
    [Field("lam", "Wavelength λ", "length", "633", "nm"),
     Field("d", "Slit separation d", "length", "0.25", "mm"),
     Field("a", "Slit width a", "length", "0.05", "mm"),
     Field("L", "Distance to screen L", "length", "1.5", "m"),
     Field("m", "Order m", None, "1", kind="int")],
    formula="bright: d sin θ = mλ,   single-slit dark: a sin θ = mλ",
    tags=("young", "interference", "diffraction", "fringe spacing"))
def slits(lam, d, a, L, m):
    if min(lam, d, a, L) <= 0:
        raise InputError("all lengths must be positive")
    out = []
    s = m * lam / d
    if abs(s) <= 1:
        th = math.asin(s)
        out += [Result(f"Double-slit bright fringe m={m}: angle", math.degrees(th), "deg"),
                Result("…position on screen", L * math.tan(th), "m")]
    else:
        out.append(Result(f"Double-slit order m={m}", "does not exist (mλ > d)"))
    out.append(Result("Fringe spacing (small angle) λL/d", lam * L / d, "m"))
    s1 = lam / a
    if s1 <= 1:
        th1 = math.asin(s1)
        out += [Result("Single-slit first minimum angle", math.degrees(th1), "deg"),
                Result("Central maximum width", 2 * L * math.tan(th1), "m"),
                Result("Bright fringes inside central max", 2 * int(d / a - 1e-12) + 1)]
    return out


@calculator(
    "grating", CAT, "Diffraction grating",
    [Field("lines", "Lines per mm", None, "600"),
     Field("lam", "Wavelength λ", "length", "589", "nm"),
     Field("m", "Order m", None, "1", kind="int"),
     Field("N", "Illuminated lines (for resolving power)", None, "", optional=True)],
    formula="d sin θ = mλ,   R = λ/Δλ = mN",
    tags=("spectrometer", "resolving power", "sodium doublet"))
def grating(lines, lam, m, N):
    if lines <= 0 or lam <= 0:
        raise InputError("inputs must be positive")
    d = 1e-3 / lines
    out = [Result("Line spacing d", d, "m"), Result("Highest order", int(d / lam))]
    s = m * lam / d
    if abs(s) > 1:
        out.insert(0, Result("Angle", f"order {m} does not exist"))
    else:
        th = math.asin(s)
        out.insert(0, Result("Diffraction angle θ", math.degrees(th), "deg"))
        out.append(Result("Angular dispersion dθ/dλ", m / (d * math.cos(th)), "rad/m"))
    if N:
        R = abs(m) * N
        out += [Result("Resolving power mN", R), Result("Smallest resolvable Δλ", lam / R, "m")]
    return out


@calculator(
    "rayleigh", CAT, "Resolution limit (Rayleigh criterion)",
    [Field("lam", "Wavelength", "length", "550", "nm"),
     Field("D", "Aperture diameter", "length", "5", "mm"),
     Field("dist", "Distance to objects (optional)", "length", "", "km", optional=True)],
    formula="θ_min = 1.22 λ / D",
    tags=("telescope", "microscope", "eye", "airy disk", "angular resolution"))
def rayleigh(lam, D, dist):
    if lam <= 0 or D <= 0:
        raise InputError("inputs must be positive")
    th = 1.22 * lam / D
    out = [Result("Angular resolution", th, "rad"),
           Result("…in arcseconds", math.degrees(th) * 3600, "arcsec")]
    if dist:
        out.append(Result("Smallest separation resolvable", th * dist, "m"))
    return out


@calculator(
    "thin_film", CAT, "Thin-film interference",
    [Field("n_film", "Film index", None, "1.33"),
     Field("t", "Film thickness", "length", "300", "nm"),
     Field("n_above", "Index above film", None, "1.0"),
     Field("n_below", "Index below film", None, "1.0")],
    formula="2 n t = (m + ½)λ or mλ depending on phase flips",
    description="Lists the visible wavelengths (380–750 nm) that are strongly reflected and "
                "the ones that are cancelled, at normal incidence. Soap bubble by default.",
    tags=("soap film", "anti-reflection coating", "oil slick", "interference"))
def thin_film(n_film, t, n_above, n_below):
    if t <= 0 or n_film <= 0:
        raise InputError("thickness and index must be positive")
    flips = (n_film > n_above) + (n_below > n_film)
    opd = 2 * n_film * t
    bright, dark = [], []
    for m in range(0, 200):
        lb = opd / (m + 0.5) if flips % 2 else (opd / m if m else None)
        ld = opd / m if flips % 2 and m else (opd / (m + 0.5) if not flips % 2 else None)
        if lb and 380e-9 <= lb <= 750e-9:
            bright.append(lb)
        if ld and 380e-9 <= ld <= 750e-9:
            dark.append(ld)
    f = lambda xs: ", ".join(f"{x * 1e9:.0f} nm" for x in xs) or "none in the visible"
    return [Result("Phase flips on reflection", flips),
            Result("Optical path difference 2nt", opd, "m"),
            Result("Reflected strongly", f(bright)),
            Result("Cancelled in reflection", f(dark)),
            Result("Quarter-wave AR thickness for 550 nm", 550e-9 / (4 * n_film), "m")]


@calculator(
    "malus", CAT, "Polarizers (Malus's law)",
    [Field("I0", "Incident intensity", None, "100"),
     Field("theta", "Angle between polarizer axes", "angle", "30", "deg"),
     Field("unpolarized", "Incident light is unpolarized?", None, "no", kind="choice", choices=("no", "yes"))],
    formula="I = I₀ cos²θ",
    tags=("polarization", "polaroid"))
def malus(I0, theta, unpolarized):
    I1 = I0 / 2 if unpolarized == "yes" else I0
    return [Result("After first polarizer", I1), Result("After analyzer", I1 * math.cos(theta) ** 2)]


@calculator(
    "string_waves", CAT, "Standing waves on a string / in a pipe",
    [Field("T", "Tension", "force", "100", "N"),
     Field("mu", "Linear density μ (kg/m)", None, "0.01"),
     Field("L", "Length", "length", "0.65", "m"),
     Field("n", "Harmonic n", None, "1", kind="int")],
    formula="v = √(T/μ),   fₙ = n v / 2L",
    tags=("harmonics", "guitar", "resonance", "standing wave"))
def string_waves(T, mu, L, n):
    if T <= 0 or mu <= 0 or L <= 0 or n < 1:
        raise InputError("inputs must be positive")
    v = math.sqrt(T / mu)
    return [Result("Wave speed", v, "m/s"), Result(f"Frequency f_{n}", n * v / (2 * L), "Hz"),
            Result(f"Wavelength λ_{n}", 2 * L / n, "m"),
            Result("Fundamental", v / (2 * L), "Hz")]


@calculator(
    "doppler_sound", CAT, "Doppler effect (sound)",
    [Field("f", "Source frequency", "frequency", "440", "Hz"),
     Field("vs", "Source speed toward observer", "speed", "30", "m/s"),
     Field("vo", "Observer speed toward source", "speed", "0", "m/s"),
     Field("v", "Speed of sound", "speed", "343", "m/s")],
    formula="f' = f (v + v_o) / (v − v_s)",
    description="Positive speeds mean moving toward the other one; use negative for moving away.",
    tags=("siren", "acoustics"))
def doppler_sound(f, vs, vo, v):
    if v <= 0 or vs >= v:
        raise InputError("source must be slower than sound")
    fp = f * (v + vo) / (v - vs)
    return [Result("Observed frequency", fp, "Hz"), Result("Shift", fp - f, "Hz")]


@calculator(
    "decibel", CAT, "Sound level (decibels)",
    [Field("I", "Intensity (W/m²)", None, "", optional=True),
     Field("dB", "Level (dB)", None, "60", optional=True)],
    formula="β = 10 log₁₀(I / 10⁻¹² W/m²)",
    tags=("loudness", "acoustics", "intensity"))
def decibel(I, dB):
    if (I is None) == (dB is None):
        raise InputError("fill in exactly one")
    if I is None:
        I = 1e-12 * 10 ** (dB / 10)
    if I <= 0:
        raise InputError("intensity must be positive")
    return [Result("Intensity", I, "W/m²"), Result("Level", 10 * math.log10(I / 1e-12), "dB")]
