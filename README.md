# Quantum Calculator

I started this as a calculator for my PHYSICS 112 class: a Tkinter window with a few tabs for hydrogen transitions, binding energy, de Broglie wavelengths and some thermodynamics. Version 2 turns it into a general toolkit for the calculations a physics major keeps running into, from modern physics homework to E&M problem sets to lab reports.

It has 74 calculators, 15 interactive plots, a unit converter and a table of constants. It also does error propagation and curve fitting, because those are what eat up the most time in lab reports.

![Calculator tab](docs/calculator.png)

## What's in it

**Quantum mechanics.** Photon energy/wavelength/frequency, photoelectric effect, de Broglie wavelength for any particle (relativistic, with the non-relativistic answer alongside for comparison), thermal de Broglie wavelength, particle in a 1D and 3D box (with degeneracy counting), harmonic oscillator, tunneling through a square barrier, potential step, Heisenberg uncertainty, Compton scattering, blackbody radiation, the free-electron Fermi gas, and Fermi–Dirac / Bose–Einstein / Boltzmann occupancy.

**Atomic physics.** Hydrogen-like atoms in the Bohr model with reduced-mass correction, spectral lines from the Rydberg formula (it names the line for you, e.g. "Balmer-β"), angular momentum coupling with the Landé g-factor and Zeeman splitting, ESR/NMR resonance frequencies, and Bragg diffraction.

**Nuclear physics.** Binding energy and mass defect (a built-in table of AME2020 atomic masses covers about 60 common nuclides), the semi-empirical mass formula term by term, nuclear radius and density, Coulomb barrier, radioactive decay and activity, reaction and decay Q-values (type `U-235 + n` → `Ba-141 + Kr-92 + 3n`), and E = mc².

**Relativity.** Time dilation and length contraction, relativistic energy and momentum, velocity addition, relativistic Doppler shift and redshift, Lorentz transformation of an event, threshold energy for fixed-target reactions, and gravitational time dilation / Schwarzschild radius.

**Electromagnetism.** Coulomb's law, parallel-plate capacitors, RC and RLC circuits (resonance, Q, impedance, phase), magnetic fields of wires, loops, solenoids and toroids, cyclotron motion, EM wave intensity and radiation pressure, series/parallel combinations, the Hall effect, and skin depth.

**Optics and waves.** Thin lenses and mirrors, Snell's law with Fresnel reflectance and Brewster/critical angles, single and double slits, diffraction gratings, Rayleigh resolution, thin-film interference, Malus's law, standing waves, sound Doppler and decibels.

**Thermodynamics and stat mech.** Temperature conversion, the ideal gas law (pick which variable to solve for), molecular speeds and mean free path, isothermal/adiabatic/isobaric processes with work, heat and entropy, Carnot efficiency and COP, calorimetry, Stefan–Boltzmann radiation, two-level Boltzmann populations, and Einstein and Debye heat capacities.

**Classical mechanics.** Projectiles, the pendulum with its exact large-amplitude period, damped and driven oscillators, circular orbits, Kepler's third law, 1D collisions, and moments of inertia with rolling.

**Lab tools.** These are the ones I use most:

- **Error propagation.** Give it a formula and your measurements as `L = 0.750 ± 0.002`. It returns the result with its uncertainty, rounded the way lab manuals want, and tells you which measurement contributes most of the error.
- **Linear least-squares fit.** Paste x, y and (optionally) σ_y columns straight from a spreadsheet. You get slope and intercept with errors, R², and χ²/dof when you supply error bars.
- **Statistics.** Mean, standard deviation and standard error for repeated measurements.
- **Percent error and agreement test.** Shows how many σ apart two values are.
- **Scientific calculator.** Every physical constant is available as a name.

**Plots.** Particle-in-a-box and harmonic oscillator wavefunctions, hydrogen radial probability densities, blackbody spectra, a parent → daughter decay chain, the binding-energy-per-nucleon curve against real data, barrier transmission vs energy, Maxwell–Boltzmann and Fermi–Dirac distributions, RLC resonance curves, N-slit interference, γ vs β, Debye vs Einstein heat capacity, your own lab data with a fitted line, and a general "plot any f(x)". Plots can be saved as PNG, PDF or SVG.

![Plots tab](docs/plots.png)

## Running it

You need Python 3.8 or newer. Plotting also needs matplotlib. Everything else runs on the standard library, so the calculators still work if matplotlib isn't installed.

```bash
git clone https://github.com/AndrewsDuah/Quantum-Calculator.git
cd Quantum-Calculator
pip install -r requirements.txt
python run.py
```

`python -m quantum_calculator` also opens the app.

On Linux you may need Tkinter from your package manager first (`sudo apt install python3-tk` on Ubuntu/Debian). Windows and macOS Python installers include it already.

## Tips for using it

- **Type expressions, not just numbers.** Any box accepts things like `2*pi`, `0.5*c`, `sqrt(2)*hbar` or `13.6/4`. The constant names are listed on the Constants tab.
- **Units.** Every dimensional input has a unit menu, or you can type the unit after the number: `500 nm`, `2.5 MeV`, `0.8 c`, `1 M_sun`. Masses can be given in `m_e`, `m_p`, `u` or `MeV/c²`.
- **"Fill exactly one" calculators.** Photon, de Broglie and relativistic energy work this way: fill in whichever quantity you know and leave the others blank.
- **Keys.** Enter or Ctrl+Enter calculates, Ctrl+F jumps to search, and F2 switches between the dark and light themes.
- **Search** matches topics as well as names, so `balmer`, `fission`, `chi squared` or `stm` will find the right calculator.
- **History.** Every calculation goes into the History panel. Double-click an entry to reload it with its inputs, or export the whole session to CSV.
- **Copying.** Double-click a result row to copy just that value, or use "Copy results" for everything.
- **Precision.** The significant-figures box in the top right controls how results are displayed.

![Error propagation](docs/error-propagation.png)

## Command line and Python

The calculators also work without the GUI, which is handy for checking homework quickly or scripting:

```bash
python -m quantum_calculator list                     # everything, grouped by topic
python -m quantum_calculator list tunnel              # search
python -m quantum_calculator info rydberg             # inputs, units and defaults
python -m quantum_calculator rydberg n_up=4 n_low=2
python -m quantum_calculator debroglie ke="50 keV" m="1 m_p"
python -m quantum_calculator q_value reactants="d + t" products="alpha + n"
python -m quantum_calculator eval "h*c/(656*nm)/eV"
python -m quantum_calculator convert 1 eV cm-1
python -m quantum_calculator const
```

```python
from quantum_calculator import run

for r in run("binding", nuclide="U-235"):
    print(r.label, r.value, r.unit)
```

## How it's organised

```
quantum_calculator/
    constants.py      CODATA 2018 constants (one place to update them)
    units.py          unit tables and conversion
    expr.py           safe expression parser used by every input box
    registry.py       Field / Result / @calculator, plus number formatting
    physics/          one module per topic: quantum, atomic, nuclear,
                      relativity, electromagnetism, optics, thermo,
                      mechanics, lab, nuclides (mass table)
    plots.py          plot definitions (they just return numbers)
    gui.py            the Tkinter app
    cli.py            command-line interface
tests/                checks against textbook and reference values
legacy/               the original version-1 scripts
```

The GUI has no physics in it. Each calculator is an ordinary function with a decorator describing its inputs, and the GUI, command line and Python API are all built from that. Adding a calculator therefore looks like this:

```python
from quantum_calculator.registry import calculator, Field, Result
from quantum_calculator import constants as K

@calculator("escape", "Classical Mechanics", "Escape speed",
            [Field("M", "Planet mass", "mass", "1", "M_earth"),
             Field("R", "Radius", "length", "6371", "km")],
            formula="v = √(2GM/R)")
def escape(M, R):
    return [Result("Escape speed", (2 * K.G * M / R) ** 0.5, "m/s")]
```

Inputs reach your function already in SI units. Put the function in one of the `physics/` modules and it appears in the app.

## Accuracy and conventions

- Constants are CODATA 2018. Nuclide masses are atomic masses from AME2020.
- Binding energies use atomic masses with m(¹H), so electron masses cancel. Q-values do the same, which is correct for α decay, β⁻ decay and ordinary reactions. For β⁺ decay, subtract 1.022 MeV yourself.
- The Rydberg and Bohr calculators include the reduced-mass correction by default. Set the nucleus mass to 0 for the textbook "infinitely heavy nucleus" numbers. This is why H-α comes out as 656.47 nm here rather than the 656.1 nm the old version gave with a flat 13.6 eV.
- Kinematics in the de Broglie and relativity calculators is fully relativistic.
- The thin lens uses the "real is positive" sign convention.
- Error propagation is first order and assumes independent variables.

The tests compare results with known values: H-α, the Fe-56 binding energy, D-T fusion Q, the copper Fermi energy, the ISS orbital period, the exact pendulum period at 90°, the antiproton production threshold, normalisation of the hydrogen and oscillator wavefunctions, and others. Run them with:

```bash
python -m unittest discover tests
```

## The old version

The original v1 scripts are kept in `legacy/` for reference. Everything they could do is in v2. Atomic transitions became "Spectral line", the three de Broglie tabs became one calculator that takes any particle, and the nuclear-radius, Bohr-radius and thermodynamics tabs each have their own calculators now.

## Ideas for later

- A numerical Schrödinger solver for arbitrary 1D potentials (shooting method)
- Hydrogen orbitals in 3D
- Non-linear curve fitting (exponential decay, Gaussian peaks)
- A web version that works on a phone

Issues and pull requests are welcome.

## Author

Andrews ([GitHub](https://github.com/AndrewsDuah))
