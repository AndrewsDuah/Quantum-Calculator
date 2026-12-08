"""Physical constants (CODATA 2018 recommended values, SI units).

Everything in the package pulls its numbers from here so there is exactly one
place to update when CODATA publishes new values.
"""

import math

pi = math.pi

# --- exact SI defining constants ---
h = 6.62607015e-34            # Planck constant, J s
hbar = h / (2 * pi)           # reduced Planck constant, J s
c = 299792458.0               # speed of light, m/s
e = 1.602176634e-19           # elementary charge, C
k_B = 1.380649e-23            # Boltzmann constant, J/K
N_A = 6.02214076e23           # Avogadro constant, 1/mol
R = N_A * k_B                 # molar gas constant, J/(mol K)

# --- measured constants ---
G = 6.67430e-11               # Newtonian gravitation, m^3/(kg s^2)
m_e = 9.1093837015e-31        # electron mass, kg
m_p = 1.67262192369e-27       # proton mass, kg
m_n = 1.67492749804e-27       # neutron mass, kg
m_mu = 1.883531627e-28        # muon mass, kg
m_d = 3.3435837724e-27        # deuteron mass, kg
m_alpha = 6.6446573357e-27    # alpha particle mass, kg
u = 1.66053906660e-27         # atomic mass unit, kg
eps0 = 8.8541878128e-12       # vacuum permittivity, F/m
mu0 = 1.25663706212e-6        # vacuum permeability, N/A^2
alpha = 7.2973525693e-3       # fine-structure constant
a0 = 5.29177210903e-11        # Bohr radius, m
R_inf = 10973731.568160       # Rydberg constant, 1/m
E_h = 4.3597447222071e-18     # Hartree energy, J
sigma_SB = 5.670374419e-8     # Stefan-Boltzmann, W/(m^2 K^4)
b_wien = 2.897771955e-3       # Wien displacement constant, m K
mu_B = 9.2740100783e-24       # Bohr magneton, J/T
mu_N = 5.0507837461e-27       # nuclear magneton, J/T
g_e = 2.00231930436256        # electron g-factor (magnitude)
g_p = 5.5856946893            # proton g-factor
g_n_factor = 3.82608545       # neutron g-factor (magnitude)
lambda_C = 2.42631023867e-12  # electron Compton wavelength, m
r_e = 2.8179403262e-15        # classical electron radius, m
Phi0 = 2.067833848e-15        # magnetic flux quantum, Wb
k_e = 1 / (4 * pi * eps0)     # Coulomb constant, N m^2/C^2

# --- handy energy equivalents ---
eV = e                        # 1 eV in J
u_MeV = 931.49410242          # atomic mass unit energy equivalent, MeV
m_e_MeV = 0.51099895000
m_p_MeV = 938.27208816
m_n_MeV = 939.56542052

# --- astronomy / everyday ---
g_n = 9.80665                 # standard gravity, m/s^2
atm = 101325.0                # standard atmosphere, Pa
M_sun = 1.98847e30            # kg
R_sun = 6.957e8               # m
M_earth = 5.9722e24           # kg
R_earth = 6.3781e6            # m (equatorial)
AU = 1.495978707e11           # m
ly = 9.4607304725808e15       # m
pc = 3.0856775814913673e16    # m


# Table shown in the GUI "Constants" tab and used by the expression parser.
# name -> (value, unit, description)
TABLE = {
    "c": (c, "m/s", "Speed of light in vacuum"),
    "h": (h, "J·s", "Planck constant"),
    "hbar": (hbar, "J·s", "Reduced Planck constant ħ"),
    "e": (e, "C", "Elementary charge"),
    "k_B": (k_B, "J/K", "Boltzmann constant"),
    "N_A": (N_A, "1/mol", "Avogadro constant"),
    "R": (R, "J/(mol·K)", "Molar gas constant"),
    "G": (G, "m³/(kg·s²)", "Gravitational constant"),
    "m_e": (m_e, "kg", "Electron mass"),
    "m_p": (m_p, "kg", "Proton mass"),
    "m_n": (m_n, "kg", "Neutron mass"),
    "m_mu": (m_mu, "kg", "Muon mass"),
    "m_d": (m_d, "kg", "Deuteron mass"),
    "m_alpha": (m_alpha, "kg", "Alpha particle mass"),
    "u": (u, "kg", "Atomic mass unit"),
    "eps0": (eps0, "F/m", "Vacuum permittivity ε₀"),
    "mu0": (mu0, "N/A²", "Vacuum permeability μ₀"),
    "k_e": (k_e, "N·m²/C²", "Coulomb constant 1/(4πε₀)"),
    "alpha": (alpha, "", "Fine-structure constant"),
    "a0": (a0, "m", "Bohr radius"),
    "R_inf": (R_inf, "1/m", "Rydberg constant"),
    "E_h": (E_h, "J", "Hartree energy"),
    "sigma_SB": (sigma_SB, "W/(m²·K⁴)", "Stefan–Boltzmann constant"),
    "b_wien": (b_wien, "m·K", "Wien displacement constant"),
    "mu_B": (mu_B, "J/T", "Bohr magneton"),
    "mu_N": (mu_N, "J/T", "Nuclear magneton"),
    "g_e": (g_e, "", "Electron g-factor (magnitude)"),
    "lambda_C": (lambda_C, "m", "Electron Compton wavelength"),
    "r_e": (r_e, "m", "Classical electron radius"),
    "Phi0": (Phi0, "Wb", "Magnetic flux quantum"),
    "g_n": (g_n, "m/s²", "Standard gravity"),
    "atm": (atm, "Pa", "Standard atmosphere"),
    "M_sun": (M_sun, "kg", "Solar mass"),
    "R_sun": (R_sun, "m", "Solar radius"),
    "M_earth": (M_earth, "kg", "Earth mass"),
    "R_earth": (R_earth, "m", "Earth radius"),
    "AU": (AU, "m", "Astronomical unit"),
    "ly": (ly, "m", "Light year"),
    "pc": (pc, "m", "Parsec"),
}
