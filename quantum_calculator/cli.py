"""Command-line interface.

    python -m quantum_calculator                 # open the GUI
    python -m quantum_calculator list            # list calculators
    python -m quantum_calculator info rydberg    # show a calculator's inputs
    python -m quantum_calculator rydberg n_up=4 n_low=2
    python -m quantum_calculator debroglie ke="50 keV" m="1 m_p"
    python -m quantum_calculator eval "h*c/(656*nm)/eV"
    python -m quantum_calculator convert 13.6 eV nm^-1   (same-dimension units only)
    python -m quantum_calculator const
"""

import sys

from . import REGISTRY, categories, search
from .registry import fmt_result, InputError
from . import units
from .expr import evaluate, ExpressionError
from .constants import TABLE


def _print_results(results, sig=6):
    width = max(len(r.label) for r in results)
    for r in results:
        print(f"  {r.label:<{width}}  {fmt_result(r, sig)}")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        from .gui import main as gui_main
        return gui_main()

    cmd = argv.pop(0)
    if cmd in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    if cmd in ("gui",):
        from .gui import main as gui_main
        return gui_main()
    if cmd == "list":
        query = " ".join(argv)
        hits = {c.id for c in search(query)}
        for cat, calcs in categories().items():
            shown = [c for c in calcs if c.id in hits]
            if shown:
                print(f"\n{cat}")
                for c in shown:
                    print(f"  {c.id:<20} {c.title}")
        return 0
    if cmd == "info":
        if not argv or argv[0] not in REGISTRY:
            print("usage: info <calculator id>   (see 'list')")
            return 1
        c = REGISTRY[argv[0]]
        print(f"{c.title}\n  {c.formula}\n")
        if c.description:
            print(f"  {c.description}\n")
        for f in c.fields:
            extra = f" [{f.unit}]" if f.dim else ""
            if f.kind == "choice":
                extra = f" one of: {', '.join(f.choices)}"
            opt = " (optional)" if f.optional else ""
            print(f"  {f.key:<12} {f.label}{extra}{opt}   default: {f.default!r}")
        return 0
    if cmd == "eval":
        try:
            print(f"{evaluate(' '.join(argv)):.10g}")
        except ExpressionError as exc:
            print(f"error: {exc}")
            return 1
        return 0
    if cmd == "convert":
        if len(argv) != 3:
            print("usage: convert <value> <from unit> <to unit>")
            return 1
        val, fu, tu = argv
        dim = units.find_dim(fu)
        if not dim or not units.canonical(dim, tu):
            print("error: units not recognised or not the same kind of quantity")
            return 1
        print(f"{evaluate(val)} {fu} = {units.convert(evaluate(val), dim, fu, tu):.10g} {tu}")
        return 0
    if cmd == "const":
        for name, (v, u, desc) in TABLE.items():
            print(f"  {name:<10} {v:<22.12g} {u:<12} {desc}")
        return 0
    if cmd in REGISTRY:
        calc = REGISTRY[cmd]
        raw = {}
        for arg in argv:
            if "=" not in arg:
                print(f"expected key=value, got '{arg}'")
                return 1
            k, v = arg.split("=", 1)
            raw[k.strip()] = v
        known = {f.key for f in calc.fields}
        bad = set(raw) - known
        if bad:
            print(f"unknown input(s): {', '.join(sorted(bad))}. Inputs are: {', '.join(sorted(known))}")
            return 1
        # When the user supplies some of an "exactly one of" group, blank the other defaults.
        if any(f.optional for f in calc.fields if f.key in raw):
            for f in calc.fields:
                if f.optional and f.key not in raw:
                    raw[f.key] = ""
        try:
            results = calc.run(raw)
        except (InputError, ValueError) as exc:
            print(f"error: {exc}")
            return 1
        print(calc.title)
        _print_results(results)
        return 0
    print(f"unknown command '{cmd}'. Try 'list' or 'help'.")
    return 1
