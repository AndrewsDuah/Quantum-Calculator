"""Element symbols and a small table of atomic masses.

Masses are *atomic* masses in u (neutral atom, electrons included), taken from
the 2020 Atomic Mass Evaluation. The table only holds nuclides that show up in
coursework; for anything else you can type the mass in directly.
"""

import re

SYMBOLS = [
    "n", "H", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne", "Na", "Mg", "Al", "Si", "P", "S",
    "Cl", "Ar", "K", "Ca", "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn", "Ga", "Ge",
    "As", "Se", "Br", "Kr", "Rb", "Sr", "Y", "Zr", "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd",
    "In", "Sn", "Sb", "Te", "I", "Xe", "Cs", "Ba", "La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd",
    "Tb", "Dy", "Ho", "Er", "Tm", "Yb", "Lu", "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg",
    "Tl", "Pb", "Bi", "Po", "At", "Rn", "Fr", "Ra", "Ac", "Th", "Pa", "U", "Np", "Pu", "Am", "Cm",
    "Bk", "Cf", "Es", "Fm", "Md", "No", "Lr", "Rf", "Db", "Sg", "Bh", "Hs", "Mt", "Ds", "Rg", "Cn",
    "Nh", "Fl", "Mc", "Lv", "Ts", "Og",
]
Z_OF = {sym.lower(): z for z, sym in enumerate(SYMBOLS) if z > 0}

M_NEUTRON = 1.00866491595
M_H1 = 1.00782503223
M_ELECTRON = 0.000548579909065

MASSES = {
    "H-1": 1.00782503223, "H-2": 2.01410177812, "H-3": 3.01604928,
    "He-3": 3.01602932265, "He-4": 4.00260325413,
    "Li-6": 6.0151228874, "Li-7": 7.016003437, "Be-7": 7.016928717, "Be-8": 8.005305102,
    "Be-9": 9.012183065, "B-10": 10.01293695, "B-11": 11.00930536,
    "C-12": 12.0, "C-13": 13.00335483507, "C-14": 14.0032419884,
    "N-14": 14.00307400443, "N-15": 15.00010889888,
    "O-16": 15.99491461957, "O-17": 16.99913175650, "O-18": 17.99915961286,
    "F-19": 18.99840316273, "Ne-20": 19.9924401762, "Na-23": 22.9897692820,
    "Mg-24": 23.985041697, "Al-27": 26.98153853, "Si-28": 27.97692653465,
    "P-31": 30.97376199842, "S-32": 31.9720711744, "Cl-35": 34.968852682,
    "Ar-40": 39.9623831237, "K-40": 39.963998166, "Ca-40": 39.962590863,
    "Fe-54": 53.93960899, "Fe-56": 55.93493633, "Co-59": 58.93319429, "Co-60": 59.93381630,
    "Ni-58": 57.93534241, "Ni-62": 61.92834537, "Cu-63": 62.92959772, "Zn-64": 63.92914201,
    "Sr-90": 89.90772787, "Kr-92": 91.926173094, "Ag-107": 106.9050916,
    "I-131": 130.906126375, "Cs-137": 136.90708923, "Ba-141": 140.914403,
    "Au-197": 196.96656879, "Pb-206": 205.9744653, "Pb-208": 207.9766521,
    "Bi-209": 208.9803991, "Po-210": 209.9828737, "Rn-222": 222.0175782,
    "Ra-226": 226.0254103, "Th-232": 232.0380558, "U-233": 233.0396355,
    "U-235": 235.0439301, "U-238": 238.0507884, "Pu-239": 239.0521636,
}

# Shorthand particle names allowed in reaction strings.
PARTICLES = {
    "n": ("n", M_NEUTRON), "p": ("H-1", M_H1), "d": ("H-2", MASSES["H-2"]),
    "t": ("H-3", MASSES["H-3"]), "alpha": ("He-4", MASSES["He-4"]), "a": ("He-4", MASSES["He-4"]),
    "α": ("He-4", MASSES["He-4"]), "gamma": ("γ", 0.0), "γ": ("γ", 0.0), "nu": ("ν", 0.0), "ν": ("ν", 0.0),
}

_NUCLIDE_RE = re.compile(r"^\s*(?:([A-Za-z]{1,2})\s*-?\s*(\d{1,3})|(\d{1,3})\s*-?\s*([A-Za-z]{1,2}))\s*$")


def parse_nuclide(text):
    """'Fe-56', 'fe56', '56Fe' -> ('Fe-56', Z, A). Raises ValueError."""
    m = _NUCLIDE_RE.match(text)
    if not m:
        raise ValueError(f"can't read nuclide '{text}' (try e.g. Fe-56)")
    sym, a = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3))
    z = Z_OF.get(sym.lower())
    if z is None:
        raise ValueError(f"unknown element '{sym}'")
    sym = SYMBOLS[z]
    a = int(a)
    if a < z:
        raise ValueError(f"A={a} is smaller than Z={z} for {sym}")
    return f"{sym}-{a}", z, a


def atomic_mass(name):
    """Look up a nuclide's atomic mass in u, or None if it isn't tabulated."""
    if name.strip().lower() in PARTICLES:
        return PARTICLES[name.strip().lower()][1]
    key, _, _ = parse_nuclide(name)
    return MASSES.get(key)


def parse_side(text):
    """Parse one side of a reaction: 'U-235 + n' or '2n, Ba-141' or '4.0026'.

    Returns (total mass in u, list of pretty terms).
    """
    total, terms = 0.0, []
    for raw in re.split(r"[+,]", text):
        tok = raw.strip()
        if not tok:
            continue
        m = re.match(r"^(\d+)\s*\*?\s*(\D.*)$", tok)
        count = 1
        # "3n" / "2 alpha" are multiplicities; "235U" is a nuclide written mass-first
        if m and (m.group(2).strip().lower() in PARTICLES or "*" in tok
                  or not re.match(r"^\d{1,3}\s*-?\s*[A-Za-z]{1,2}$", tok)):
            count, tok = int(m.group(1)), m.group(2).strip()
        try:
            mass = float(tok)
            label = f"{mass} u"
        except ValueError:
            if tok.lower() in PARTICLES or tok in PARTICLES:
                label, mass = PARTICLES.get(tok.lower(), PARTICLES.get(tok))
            else:
                label, _, _ = parse_nuclide(tok)
                mass = MASSES.get(label)
                if mass is None:
                    raise ValueError(f"no tabulated mass for {label}; type its mass in u instead")
        total += count * mass
        terms.append(f"{count}×{label}" if count > 1 else label)
    if not terms:
        raise ValueError("empty side of reaction")
    return total, terms
