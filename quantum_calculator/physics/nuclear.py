"""Nuclear physics: binding energy, the liquid-drop model, decay, reactions."""

import math

from .. import constants as K
from ..registry import calculator, Field, Result, InputError
from . import nuclides as N

CAT = "Nuclear Physics"

# Liquid-drop (Bethe–Weizsäcker) coefficients in MeV (Krane-style values)
A_V, A_S, A_C, A_A, A_P = 15.75, 17.8, 0.711, 23.7, 11.18


def semf_binding(Z, A):
    """Return (total BE, dict of terms) from the semi-empirical mass formula, MeV."""
    Nn = A - Z
    vol = A_V * A
    surf = -A_S * A ** (2 / 3)
    coul = -A_C * Z * (Z - 1) / A ** (1 / 3)
    asym = -A_A * (Nn - Z) ** 2 / A
    if A % 2:
        pair = 0.0
    elif Z % 2 == 0:
        pair = A_P / math.sqrt(A)
    else:
        pair = -A_P / math.sqrt(A)
    terms = {"volume": vol, "surface": surf, "Coulomb": coul, "asymmetry": asym, "pairing": pair}
    return sum(terms.values()), terms


def binding_from_mass(Z, A, mass_u):
    """Binding energy in MeV from an atomic mass in u (uses H-1 so electrons cancel)."""
    dm = Z * N.M_H1 + (A - Z) * N.M_NEUTRON - mass_u
    return dm, dm * K.u_MeV


@calculator(
    "binding", CAT, "Binding energy & mass defect",
    [Field("nuclide", "Nuclide (e.g. Fe-56, U-235)", None, "Fe-56", kind="text"),
     Field("mass", "Atomic mass in u (blank = use table)", None, "", optional=True)],
    formula="B = [Z·m(¹H) + N·mₙ − M_atom] c²",
    description="Mass defect and binding energy from the measured atomic mass. Leave the mass blank "
                "for nuclides in the built-in AME2020 table. The liquid-drop estimate is shown next to it.",
    tags=("mass defect", "mass deficit", "binding energy per nucleon", "nucleus"))
def binding(nuclide, mass):
    name, Z, A = N.parse_nuclide(nuclide)
    if mass is None:
        mass = N.MASSES.get(name)
        if mass is None:
            raise InputError(f"{name} isn't in the built-in table; type its atomic mass in u")
    if mass <= 0:
        raise InputError("mass must be positive")
    dm, B = binding_from_mass(Z, A, mass)
    Bsemf, _ = semf_binding(Z, A)
    return [Result("Nuclide", f"{name}  (Z={Z}, N={A - Z}, A={A})"),
            Result("Atomic mass used", f"{mass:.9g} u"),
            Result("Mass defect Δm", f"{dm:.7f} u"),
            Result("Binding energy B", B, "MeV"),
            Result("B per nucleon", B / A, "MeV"),
            Result("Binding energy in joules", B * 1e6 * K.eV, "J"),
            Result("Liquid-drop estimate B", Bsemf, "MeV"),
            Result("Liquid-drop B/A", Bsemf / A, "MeV")]


@calculator(
    "semf", CAT, "Semi-empirical mass formula (liquid drop)",
    [Field("Z", "Protons Z", None, "26", kind="int"),
     Field("A", "Mass number A", None, "56", kind="int")],
    formula="B = a_V A − a_S A^{2/3} − a_C Z(Z−1)/A^{1/3} − a_A (N−Z)²/A ± δ",
    tags=("weizsacker", "bethe", "stability", "liquid drop model"))
def semf(Z, A):
    if Z < 1 or A < 2 or Z > A:
        raise InputError("need 1 ≤ Z ≤ A and A ≥ 2")
    B, terms = semf_binding(Z, A)
    Z_stable = A / (2 + 0.0153 * A ** (2 / 3))
    mass_u = Z * N.M_H1 + (A - Z) * N.M_NEUTRON - B / K.u_MeV
    out = [Result(f"{name.capitalize()} term", val, "MeV") for name, val in terms.items()]
    return out + [Result("Total binding energy", B, "MeV"),
                  Result("B/A", B / A, "MeV"),
                  Result("Predicted atomic mass", f"{mass_u:.6f} u"),
                  Result("Most stable Z for this A", Z_stable)]


@calculator(
    "nuclear_radius", CAT, "Nuclear radius & density",
    [Field("A", "Mass number A", None, "56", kind="int"),
     Field("r0", "r₀", "length", "1.2", "fm")],
    formula="R = r₀ A^{1/3}",
    tags=("size", "nucleus"))
def nuclear_radius(A, r0):
    if A < 1 or r0 <= 0:
        raise InputError("A ≥ 1 and r₀ > 0")
    R = r0 * A ** (1 / 3)
    V = 4 / 3 * math.pi * R**3
    return [Result("Radius R", R, "m"),
            Result("Volume", V, "m³"),
            Result("Mass density", A * K.u / V, "kg/m³"),
            Result("Nucleon density", A / V, "m⁻³")]


@calculator(
    "coulomb_barrier", CAT, "Coulomb barrier",
    [Field("Z1", "Z₁", None, "2", kind="int"), Field("A1", "A₁", None, "4", kind="int"),
     Field("Z2", "Z₂", None, "90", kind="int"), Field("A2", "A₂", None, "230", kind="int"),
     Field("r0", "r₀", "length", "1.2", "fm")],
    formula="V_C = k Z₁Z₂e² / [r₀(A₁^{1/3} + A₂^{1/3})]",
    tags=("fusion", "alpha decay", "gamow"))
def coulomb_barrier(Z1, A1, Z2, A2, r0):
    if min(Z1, A1, Z2, A2) < 1:
        raise InputError("all Z and A must be ≥ 1")
    R = r0 * (A1 ** (1 / 3) + A2 ** (1 / 3))
    V = K.k_e * Z1 * Z2 * K.e**2 / R
    return [Result("Touching distance", R, "m"),
            Result("Barrier height", V, "J"),
            Result("Temperature for k_BT = barrier", V / K.k_B, "K")]


@calculator(
    "decay", CAT, "Radioactive decay",
    [Field("half_life", "Half-life", "time", "5730", "yr"),
     Field("t", "Elapsed time t", "time", "1000", "yr"),
     Field("N0", "Initial number of nuclei N₀ (or mass in any unit)", None, "1e20"),
     Field("fraction", "Find time to reach this fraction left", None, "", optional=True)],
    formula="N(t) = N₀ e^{−λt},   λ = ln2 / t½,   A = λN",
    tags=("half life", "activity", "carbon dating", "becquerel", "curie", "exponential"))
def decay(half_life, t, N0, fraction):
    if half_life <= 0 or N0 < 0:
        raise InputError("half-life must be positive")
    lam = math.log(2) / half_life
    frac = math.exp(-lam * t)
    A0 = lam * N0
    out = [Result("Decay constant λ", lam, "1/s"),
           Result("Mean lifetime τ", 1 / lam, "s"),
           Result("Fraction remaining", frac),
           Result("N(t)", N0 * frac),
           Result("Number decayed", N0 * (1 - frac)),
           Result("Initial activity A₀", A0, "Bq"),
           Result("Activity A(t)", A0 * frac, "Bq"),
           Result("Activity A(t) in curies", A0 * frac / 3.7e10, "Ci")]
    if fraction is not None:
        if not 0 < fraction < 1:
            raise InputError("fraction must be between 0 and 1")
        tf = -math.log(fraction) / lam
        out.append(Result(f"Time to reach {fraction:g} remaining", tf / (365.25 * 86400), "yr"))
        out.append(Result("…in seconds", tf, "s"))
    return out


@calculator(
    "q_value", CAT, "Reaction / decay Q-value",
    [Field("reactants", "Reactants", None, "U-235 + n", kind="text"),
     Field("products", "Products", None, "Ba-141 + Kr-92 + 3n", kind="text")],
    formula="Q = (Σm_initial − Σm_final) c²",
    description="Type nuclides like U-235, n, p, d, alpha, or a raw mass in u. Uses atomic masses, "
                "which handles electrons automatically for α decay, β⁻ decay and most reactions. "
                "For β⁺ decay subtract 2mₑc² = 1.022 MeV yourself.",
    tags=("fission", "fusion", "alpha decay", "energy released", "reaction"))
def q_value(reactants, products):
    mi, ti = N.parse_side(reactants)
    mf, tf = N.parse_side(products)
    Q = (mi - mf) * K.u_MeV
    return [Result("Reaction", " + ".join(ti) + "  →  " + " + ".join(tf)),
            Result("Mass before", f"{mi:.7f} u"),
            Result("Mass after", f"{mf:.7f} u"),
            Result("Q-value", Q, "MeV"),
            Result("Type", "exothermic (releases energy)" if Q > 0 else "endothermic (needs energy)"),
            Result("Energy per kg of reactants", Q * 1e6 * K.eV / (mi * K.u), "J/kg")]


@calculator(
    "mass_energy", CAT, "Mass–energy equivalence",
    [Field("m", "Mass", "mass", "1", "g")],
    formula="E = mc²",
    tags=("einstein", "rest energy", "e=mc2"))
def mass_energy(m):
    E = m * K.c**2
    return [Result("Energy", E, "J"),
            Result("In MeV", E / (1e6 * K.eV), "MeV"),
            Result("In kWh", E / 3.6e6, "kWh"),
            Result("TNT equivalent", E / 4.184e9, "tonnes TNT")]
