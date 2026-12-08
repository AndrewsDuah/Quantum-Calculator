"""Checks against textbook / reference values.

Run with:  python -m unittest discover tests     (or: pytest)
"""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from quantum_calculator import REGISTRY, run  # noqa: E402
from quantum_calculator import units, constants as K  # noqa: E402
from quantum_calculator.expr import evaluate, ExpressionError  # noqa: E402
from quantum_calculator.registry import InputError, fmt_quantity  # noqa: E402
from quantum_calculator.plots import PLOTS, hydrogen_R, qho_psi  # noqa: E402
from quantum_calculator.physics.lab import propagate, linear_fit, round_to_uncertainty  # noqa: E402


def value(results, label_start):
    for r in results:
        if r.label.startswith(label_start):
            return r.value
    raise KeyError(label_start)


class TestEveryCalculatorRuns(unittest.TestCase):
    def test_defaults(self):
        for cid, calc in REGISTRY.items():
            with self.subTest(calc=cid):
                results = calc.run({})
                self.assertTrue(results)

    def test_every_plot_runs(self):
        for pid, p in PLOTS.items():
            with self.subTest(plot=pid):
                fig = p.run({})
                self.assertTrue(fig.series)


class TestQuantum(unittest.TestCase):
    def test_h_alpha(self):
        lam = value(run("rydberg", n_up=3, n_low=2), "Wavelength")
        self.assertAlmostEqual(lam * 1e9, 656.47, places=2)

    def test_lyman_alpha_infinite_mass(self):
        lam = value(run("rydberg", n_up=2, n_low=1, M=0), "Wavelength")
        self.assertAlmostEqual(lam * 1e9, 121.502, places=2)

    def test_hydrogen_ground_state(self):
        E = value(run("hydrogen_level", n=1, M=0), "Energy")
        self.assertAlmostEqual(E / K.eV, -13.6057, places=3)

    def test_electron_100eV(self):
        lam = value(run("debroglie", m="1 m_e", ke="100 eV"), "Wavelength")
        self.assertAlmostEqual(lam * 1e12, 122.6, delta=0.1)

    def test_relativistic_electron(self):
        # 1 MeV electron: p c = sqrt(K^2 + 2 K mc^2) = 1.4220 MeV, λ = hc / pc = 0.8719 pm
        lam = value(run("debroglie", m="1 m_e", ke="1 MeV"), "Wavelength")
        self.assertAlmostEqual(lam * 1e12, 0.8719, places=3)

    def test_compton_shift_90deg(self):
        d = value(run("compton", theta=90), "Shift")
        self.assertAlmostEqual(d, K.lambda_C, delta=1e-17)

    def test_box_ground_state(self):
        E1 = value(run("box1d", L="1 nm", n1=1, n2=""), "E_1")
        self.assertAlmostEqual(E1 / K.eV, 0.376, places=3)

    def test_3d_box_degeneracy(self):
        self.assertEqual(value(run("box3d", nx=1, ny=2, nz=3), "Degeneracy"), 6)

    def test_barrier_limits(self):
        thick = value(run("barrier", E="1 eV", V0="10 eV", a="2 nm"), "Transmission")
        self.assertLess(thick, 1e-12)
        above = value(run("barrier", E="20 eV", V0="10 eV", a="0.1 nm"), "Transmission")
        self.assertGreater(above, 0.5)
        huge = value(run("barrier", E="1 eV", V0="10 eV", a="1 mm"), "Transmission")  # no overflow
        self.assertEqual(huge, 0.0)

    def test_photoelectric(self):
        r = run("photoelectric", lam="200 nm", phi="4.7 eV")
        self.assertAlmostEqual(value(r, "Stopping voltage"), 6.199 - 4.7, places=2)

    def test_fermi_copper(self):
        EF = value(run("fermi_gas"), "Fermi energy")
        self.assertAlmostEqual(EF / K.eV, 7.03, places=1)

    def test_wien_sun(self):
        lam = value(run("blackbody", T=5778), "Peak wavelength")
        self.assertAlmostEqual(lam * 1e9, 501.5, delta=0.2)

    def test_zeeman_p32(self):
        g = value(run("angular_momentum", l=1, s=0.5, j=1.5), "Landé")
        self.assertAlmostEqual(g, 4 / 3, delta=0.002)
        with self.assertRaises(InputError):
            run("angular_momentum", l=1, s=0.5, j=2.5)

    def test_esr(self):
        f = value(run("magnetic_resonance", particle="electron", B="1 T"), "Resonance")
        self.assertAlmostEqual(f / 1e9, 28.025, places=2)

    def test_nmr_proton(self):
        f = value(run("magnetic_resonance", particle="proton", B="1 T"), "Resonance")
        self.assertAlmostEqual(f / 1e6, 42.577, places=2)


class TestNuclear(unittest.TestCase):
    def test_fe56(self):
        r = run("binding", nuclide="Fe-56")
        self.assertAlmostEqual(value(r, "Binding energy B"), 492.26, places=1)
        self.assertAlmostEqual(value(r, "B per nucleon"), 8.790, places=2)

    def test_he4(self):
        self.assertAlmostEqual(value(run("binding", nuclide="4He"), "Binding energy B"), 28.296, places=2)

    def test_dt_fusion(self):
        Q = value(run("q_value", reactants="d + t", products="alpha + n"), "Q-value")
        self.assertAlmostEqual(Q, 17.589, places=2)

    def test_alpha_decay(self):
        Q = value(run("q_value", reactants="Ra-226", products="Rn-222 + He-4"), "Q-value")
        self.assertAlmostEqual(Q, 4.871, places=2)

    def test_fission_multiplicity(self):
        Q = value(run("q_value", reactants="U-235 + n", products="Ba-141 + Kr-92 + 3n"), "Q-value")
        self.assertAlmostEqual(Q, 173.3, delta=0.5)

    def test_carbon_dating(self):
        frac = value(run("decay", half_life="5730 yr", t="5730 yr"), "Fraction remaining")
        self.assertAlmostEqual(frac, 0.5, places=10)

    def test_semf_close_to_data(self):
        B = value(run("semf", Z=26, A=56), "Total binding")
        self.assertAlmostEqual(B / 492.26, 1, delta=0.02)


class TestRelativity(unittest.TestCase):
    def test_gamma(self):
        self.assertAlmostEqual(value(run("lorentz", v="0.6 c"), "Lorentz"), 1.25, places=12)

    def test_velocity_addition(self):
        w = value(run("velocity_addition", u="0.9 c", v="0.9 c"), "…as fraction")
        self.assertAlmostEqual(w, 1.8 / 1.81, places=12)

    def test_antiproton_threshold(self):
        Kth = value(run("threshold"), "Threshold kinetic")
        self.assertAlmostEqual(Kth, 6 * 938.272, delta=0.01)

    def test_gr_sun(self):
        rs = value(run("gravity_gr", M="1 M_sun"), "Schwarzschild")
        self.assertAlmostEqual(rs / 1e3, 2.953, places=2)


class TestClassical(unittest.TestCase):
    def test_projectile_45(self):
        R = value(run("projectile", v0=20, theta=45, h0=0, g=9.81), "Range")
        self.assertAlmostEqual(R, 400 / 9.81, places=6)

    def test_large_pendulum(self):
        # tabulated: T/T0 = 1.1803 at 90 degrees
        r = run("pendulum", theta0=90)
        self.assertAlmostEqual(value(r, "Exact") / value(r, "Small"), 1.18034, places=4)

    def test_iss_orbit(self):
        T = value(run("orbit"), "Period in minutes")
        self.assertAlmostEqual(T, 92.4, delta=0.2)

    def test_elastic_equal_masses_swap(self):
        r = run("collision", m1=1, m2=1, u1=3, u2=0, e=1)
        self.assertAlmostEqual(value(r, "Final velocity 1"), 0.0, places=12)
        self.assertAlmostEqual(value(r, "Final velocity 2"), 3.0, places=12)

    def test_rlc_resonance(self):
        f0 = value(run("rlc", L="10 mH", C="1 µF"), "Resonant")
        self.assertAlmostEqual(f0, 1591.549, places=2)

    def test_thin_lens(self):
        self.assertAlmostEqual(value(run("thin_lens", f="10 cm", do="30 cm"), "Image distance"), 0.15)

    def test_brewster(self):
        self.assertAlmostEqual(value(run("snell", n1=1, n2=math.sqrt(3)), "Brewster"), 60.0, places=9)

    def test_ideal_gas_stp(self):
        V = value(run("ideal_gas", solve="V", P="1 atm", n=1, T=273.15), "…in litres")
        self.assertAlmostEqual(V, 22.414, places=2)

    def test_debye_high_T(self):
        c = value(run("heat_capacity", T=3000, theta=300), "Debye C_V / 3R")
        self.assertAlmostEqual(c, 1.0, places=2)


class TestLabTools(unittest.TestCase):
    def test_propagation_product(self):
        # f = x*y, relative errors add in quadrature
        f, s, _ = propagate("x*y", {"x": (2.0, 0.02), "y": (3.0, 0.06)})
        self.assertAlmostEqual(f, 6.0)
        self.assertAlmostEqual(s / f, math.hypot(0.01, 0.02), places=6)

    def test_linear_fit_exact(self):
        fit = linear_fit([0, 1, 2, 3], [1, 3, 5, 7])
        self.assertAlmostEqual(fit["slope"], 2.0)
        self.assertAlmostEqual(fit["intercept"], 1.0)
        self.assertAlmostEqual(fit["r2"], 1.0)

    def test_weighted_fit_errors(self):
        fit = linear_fit([1, 2, 3], [2, 4, 6], [0.1, 0.1, 0.1])
        # σ_b = σ / sqrt(Σ(x - x̄)²) = 0.1 / sqrt(2)
        self.assertAlmostEqual(fit["s_slope"], 0.1 / math.sqrt(2), places=9)

    def test_rounding(self):
        self.assertEqual(round_to_uncertainty(9.80215, 0.0621), "9.80 ± 0.06")
        self.assertEqual(round_to_uncertainty(1234.5, 12.3), "1234 ± 12")

    def test_statistics(self):
        r = run("statistics", data="1 2 3 4 5")
        self.assertAlmostEqual(value(r, "Sample std"), math.sqrt(2.5))


class TestInfrastructure(unittest.TestCase):
    def test_expressions(self):
        self.assertAlmostEqual(evaluate("2^10"), 1024)
        self.assertAlmostEqual(evaluate("h*c/(500*nm)/eV"), 2.4797, places=4)
        self.assertAlmostEqual(evaluate("sind(30)"), 0.5)
        for bad in ("__import__('os')", "open('x')", "x.y", "[1,2]", "lambda: 1"):
            with self.assertRaises(ExpressionError):
                evaluate(bad)

    def test_units(self):
        self.assertAlmostEqual(units.convert(1, "energy", "eV", "J"), K.eV)
        self.assertAlmostEqual(units.convert(100, "temperature", "°C", "°F"), 212)
        self.assertAlmostEqual(units.convert(1, "length", "Å", "nm"), 0.1)
        self.assertAlmostEqual(units.convert(1, "energy", "cm⁻¹", "meV"), 0.123984, places=5)

    def test_unit_typed_in_box(self):
        a = value(run("photon", lam="500 nm"), "Energy")
        b = value(run("photon", lam="0.5", units={"lam": "µm"}), "Energy")
        self.assertAlmostEqual(a, b)

    def test_formatting(self):
        self.assertEqual(fmt_quantity(656.47e-9, "m"), "656.47 nm")
        self.assertEqual(fmt_quantity(0.99999999999, "s"), "1 s")

    def test_wavefunction_normalisation(self):
        dx = 0.01
        for n, l in ((1, 0), (2, 1), (3, 2), (4, 0)):
            total = sum((r * hydrogen_R(n, l, r)) ** 2 for r in [i * dx for i in range(1, 8000)]) * dx
            self.assertAlmostEqual(total, 1.0, places=3)
        for n in (0, 3, 10):
            total = sum(qho_psi(n, x) ** 2 for x in [-15 + i * dx for i in range(3000)]) * dx
            self.assertAlmostEqual(total, 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
