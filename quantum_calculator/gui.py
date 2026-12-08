"""Tkinter desktop app.

The forms are generated from the calculator registry, so this file only knows
how to lay out a Field, never anything about physics.
"""

import csv
import math
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from . import __version__, REGISTRY, categories, search
from .registry import fmt_result, InputError
from .plots import PLOTS
from . import units
from .constants import TABLE
from .expr import evaluate, ExpressionError

try:
    import matplotlib
    matplotlib.use("TkAgg")
    from matplotlib.figure import Figure as MplFigure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
    HAVE_MPL = True
except Exception:  # matplotlib is optional; only the Plots tab needs it
    HAVE_MPL = False

THEMES = {
    "dark": dict(bg="#0f172a", card="#111827", field="#0b1220", fg="#e5e7eb", sub="#94a3b8",
                 accent="#22d3ee", accent_fg="#0f172a", select="#1e40af", border="#1f2937"),
    "light": dict(bg="#f1f5f9", card="#ffffff", field="#ffffff", fg="#0f172a", sub="#475569",
                  accent="#0284c7", accent_fg="#ffffff", select="#bae6fd", border="#cbd5e1"),
}
PLOT_COLORS = ["#22d3ee", "#f472b6", "#a3e635", "#fbbf24", "#a78bfa", "#fb7185", "#34d399", "#60a5fa"]
FONT = ("Segoe UI", 10)
MONO = ("Consolas", 10)


class Tooltip:
    def __init__(self, widget, text):
        self.widget, self.text, self.tip = widget, text, None
        widget.bind("<Enter>", self.show, add="+")
        widget.bind("<Leave>", self.hide, add="+")

    def show(self, _=None):
        if self.tip or not self.text:
            return
        x = self.widget.winfo_rootx() + 16
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.tip = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        tk.Label(tw, text=self.text, justify="left", background="#111827", foreground="#f9fafb",
                 relief="solid", borderwidth=1, font=("Segoe UI", 9), wraplength=360).pack(ipadx=6, ipady=3)

    def hide(self, _=None):
        if self.tip:
            self.tip.destroy()
            self.tip = None


class ScrollFrame(ttk.Frame):
    """A frame with a vertical scrollbar, for long forms."""

    def __init__(self, parent, **kw):
        super().__init__(parent, **kw)
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = ttk.Frame(self.canvas, style="Card.TFrame")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self.canvas.configure(yscrollcommand=self.vsb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.vsb.pack(side="right", fill="y")
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.inner.bind_all(seq, self._wheel, add="+")

    def fit(self, max_height):
        """Size the viewport to the content, showing the scrollbar only if it's needed."""
        self.inner.update_idletasks()
        need = self.inner.winfo_reqheight()
        self.canvas.configure(height=min(need, max_height))
        self.canvas.yview_moveto(0)
        if need > max_height:
            self.vsb.pack(side="right", fill="y")
        else:
            self.vsb.pack_forget()

    def _wheel(self, event):
        w = event.widget
        while w is not None:
            if w is self.canvas:
                break
            w = getattr(w, "master", None)
        else:
            return
        delta = -1 if getattr(event, "num", 0) == 4 or getattr(event, "delta", 0) > 0 else 1
        self.canvas.yview_scroll(delta, "units")


class FieldWidget:
    """One labelled input row: entry (or combobox / text box) plus a unit picker."""

    def __init__(self, app, parent, field, row):
        self.field = field
        self.unit_box = None
        lbl = ttk.Label(parent, text=field.label + ("" if not field.optional else "  (optional)"))
        lbl.grid(row=row, column=0, sticky="ne" if field.kind == "multiline" else "e", padx=(8, 6), pady=4)
        if field.help:
            Tooltip(lbl, field.help)
            lbl.configure(text=lbl.cget("text") + "  ⓘ")
        if field.kind == "choice":
            self.var = tk.StringVar(value=field.default or field.choices[0])
            self.widget = ttk.Combobox(parent, textvariable=self.var, values=field.choices,
                                       state="readonly", width=28)
        elif field.kind == "multiline":
            self.widget = tk.Text(parent, height=7, width=44, font=MONO, wrap="none",
                                  relief="flat", padx=6, pady=4, undo=True)
            app.style_text(self.widget)
            self.widget.insert("1.0", field.default)
        else:
            self.var = tk.StringVar(value=field.default)
            width = 44 if field.kind == "text" else 22
            self.widget = ttk.Entry(parent, textvariable=self.var, width=width, font=FONT)
            self.widget.bind("<Return>", lambda e: app.calculate())
        self.widget.grid(row=row, column=1, sticky="we", padx=4, pady=4)
        if field.help:
            Tooltip(self.widget, field.help)
        if field.dim:
            self.unit_var = tk.StringVar(value=field.unit)
            self.unit_box = ttk.Combobox(parent, textvariable=self.unit_var, values=units.units_for(field.dim),
                                         state="readonly", width=9)
            self.unit_box.grid(row=row, column=2, sticky="w", padx=4)

    def get(self):
        if self.field.kind == "multiline":
            return self.widget.get("1.0", "end").rstrip("\n")
        return self.var.get()

    def set(self, value):
        if self.field.kind == "multiline":
            self.widget.delete("1.0", "end")
            self.widget.insert("1.0", value)
        else:
            self.var.set(value)

    def unit(self):
        return self.unit_var.get() if self.unit_box else None


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"Quantum Calculator {__version__}")
        self.geometry("1360x860")
        self.minsize(1050, 680)
        self.style = ttk.Style(self)
        self.theme_name = "dark"
        self.sig = tk.IntVar(value=6)
        self.history = []          # (calc title, inputs text, result text)
        self.saved_inputs = {}     # calc id -> (values, units) so switching tabs keeps your numbers
        self.current = None
        self.field_widgets = []
        self.last_results = []
        self._text_widgets = []
        self._canvases = []

        self._apply_theme()
        self._build_header()
        self.status = ttk.Label(self, text="Ready. Enter or Ctrl+Enter calculates, Ctrl+F searches, F2 switches theme.",
                                style="Status.TLabel")
        self.status.pack(side="bottom", fill="x", padx=14, pady=(0, 8))
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=12, pady=(0, 6))
        self._build_calculators_tab()
        self._build_plots_tab()
        self._build_units_tab()
        self._build_constants_tab()

        self.bind_all("<Control-Return>", lambda e: self.calculate())
        self.bind_all("<Control-f>", lambda e: (self.nb.select(0), self.search_entry.focus_set()))
        self.bind_all("<F2>", lambda e: self.toggle_theme())
        self._select_first()

    # ------------------------------------------------------------ theme
    def _apply_theme(self):
        t = THEMES[self.theme_name]
        self.t = t
        s = self.style
        s.theme_use("clam")
        self.configure(bg=t["bg"])
        s.configure(".", background=t["card"], foreground=t["fg"], font=FONT, bordercolor=t["border"],
                    fieldbackground=t["field"], troughcolor=t["bg"])
        s.configure("TFrame", background=t["card"])
        s.configure("Card.TFrame", background=t["card"])
        s.configure("Bg.TFrame", background=t["bg"])
        s.configure("TLabel", background=t["card"], foreground=t["fg"])
        s.configure("Hdr.TLabel", background=t["bg"], foreground=t["fg"], font=("Segoe UI Semibold", 18))
        s.configure("Sub.TLabel", background=t["bg"], foreground=t["sub"])
        s.configure("Title.TLabel", font=("Segoe UI Semibold", 14))
        s.configure("Formula.TLabel", foreground=t["accent"], font=("Cambria Math", 12))
        s.configure("Desc.TLabel", foreground=t["sub"])
        s.configure("Status.TLabel", background=t["bg"], foreground=t["sub"], font=("Segoe UI", 9))
        s.configure("TNotebook", background=t["bg"], borderwidth=0)
        s.configure("TNotebook.Tab", padding=(16, 8), font=("Segoe UI Semibold", 10),
                    background=t["bg"], foreground=t["sub"])
        s.map("TNotebook.Tab", background=[("selected", t["card"])], foreground=[("selected", t["fg"])])
        s.configure("TButton", padding=(10, 5), background=t["border"], foreground=t["fg"])
        s.map("TButton", background=[("active", t["select"])])
        s.configure("Accent.TButton", background=t["accent"], foreground=t["accent_fg"],
                    font=("Segoe UI Semibold", 10))
        s.map("Accent.TButton", background=[("active", t["fg"])])
        s.configure("TEntry", fieldbackground=t["field"], foreground=t["fg"], insertcolor=t["fg"])
        s.configure("TCombobox", fieldbackground=t["field"], foreground=t["fg"], background=t["card"],
                    arrowcolor=t["fg"])
        s.map("TCombobox", fieldbackground=[("readonly", t["field"])], foreground=[("readonly", t["fg"])])
        s.configure("Treeview", background=t["field"], fieldbackground=t["field"], foreground=t["fg"],
                    rowheight=26, borderwidth=0)
        s.configure("Treeview.Heading", background=t["border"], foreground=t["fg"], font=("Segoe UI Semibold", 10))
        s.map("Treeview", background=[("selected", t["select"])], foreground=[("selected", t["fg"])])
        s.configure("TPanedwindow", background=t["bg"])
        s.configure("TSeparator", background=t["border"])
        self.option_add("*TCombobox*Listbox.background", t["field"])
        self.option_add("*TCombobox*Listbox.foreground", t["fg"])
        for w in self._text_widgets:
            if w.winfo_exists():
                self._color_text(w)
        for c in self._canvases:
            if c.winfo_exists():
                c.configure(bg=t["card"])
        if getattr(self, "fig", None) is not None and getattr(self, "_last_plot", None):
            self._draw_figure(self._last_plot)

    def style_text(self, w):
        self._text_widgets.append(w)
        self._color_text(w)

    def _color_text(self, w):
        t = self.t
        w.configure(bg=t["field"], fg=t["fg"], selectbackground=t["select"],
                    highlightthickness=1, highlightbackground=t["border"], highlightcolor=t["accent"])
        if isinstance(w, tk.Text):
            w.configure(insertbackground=t["fg"])
        else:
            w.configure(selectforeground=t["fg"])

    def toggle_theme(self):
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self._apply_theme()
        self.set_status(f"{self.theme_name.capitalize()} theme.")

    def set_status(self, msg):
        self.status.configure(text=msg)

    # ------------------------------------------------------------ header
    def _build_header(self):
        top = ttk.Frame(self, style="Bg.TFrame")
        top.pack(fill="x", padx=14, pady=(12, 8))
        left = ttk.Frame(top, style="Bg.TFrame")
        left.pack(side="left")
        ttk.Label(left, text="⚛  Quantum Calculator", style="Hdr.TLabel").pack(anchor="w")
        n = len(REGISTRY)
        ttk.Label(left, text=f"{n} calculators · {len(PLOTS)} plots · unit converter · constants  —  "
                             "type numbers, expressions (2*pi, 0.5*c) or units (500 nm)",
                  style="Sub.TLabel").pack(anchor="w")
        right = ttk.Frame(top, style="Bg.TFrame")
        right.pack(side="right")
        ttk.Label(right, text="Significant figures", style="Sub.TLabel").pack(side="left", padx=(0, 4))
        sb = ttk.Spinbox(right, from_=2, to=12, width=4, textvariable=self.sig, command=self._resig)
        sb.pack(side="left", padx=(0, 12))
        ttk.Button(right, text="☀ / ☾", command=self.toggle_theme).pack(side="left")

    def _resig(self):
        if self.last_results:
            self._show_results(self.last_results, log=False)

    # ------------------------------------------------------------ calculators tab
    def _build_calculators_tab(self):
        tab = ttk.Frame(self.nb, style="Bg.TFrame")
        self.nb.add(tab, text="  Calculators  ")
        pw = ttk.PanedWindow(tab, orient="horizontal")
        pw.pack(fill="both", expand=True)

        # left: search + tree
        left = ttk.Frame(pw, style="Card.TFrame", width=310)
        ttk.Label(left, text="🔍  Search calculators", style="Desc.TLabel").pack(anchor="w", padx=8, pady=(8, 0))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(left, textvariable=self.search_var)
        self.search_entry.pack(fill="x", padx=8, pady=(2, 4))
        Tooltip(self.search_entry, "Search by name or topic: try 'tunneling', 'balmer', 'error', 'fission'")
        self.search_var.trace_add("write", lambda *a: self._fill_tree())
        self.tree = ttk.Treeview(left, show="tree", selectmode="browse")
        self.tree.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        pw.add(left, weight=1)

        # middle: form + results
        mid = ttk.Frame(pw, style="Card.TFrame")
        self.title_lbl = ttk.Label(mid, text="", style="Title.TLabel")
        self.title_lbl.pack(anchor="w", padx=14, pady=(12, 0))
        self.formula_lbl = ttk.Label(mid, text="", style="Formula.TLabel", wraplength=640, justify="left")
        self.formula_lbl.pack(anchor="w", padx=14, pady=(4, 0))
        self.desc_lbl = ttk.Label(mid, text="", style="Desc.TLabel", wraplength=640, justify="left")
        self.desc_lbl.pack(anchor="w", padx=14, pady=(4, 6))
        self.form_scroll = ScrollFrame(mid)
        self._canvases.append(self.form_scroll.canvas)
        self.form_scroll.canvas.configure(bg=self.t["card"], height=250)
        self.form_scroll.pack(fill="both", expand=False, padx=8)
        self.form = self.form_scroll.inner

        btns = ttk.Frame(mid)
        btns.pack(fill="x", padx=14, pady=8)
        ttk.Button(btns, text="Calculate  ⏎", style="Accent.TButton", command=self.calculate).pack(side="left")
        ttk.Button(btns, text="Reset", command=self._reset_form).pack(side="left", padx=6)
        ttk.Button(btns, text="Copy results", command=self._copy_results).pack(side="left")

        self.results = ttk.Treeview(mid, columns=("q", "v"), show="headings", height=10)
        self.results.heading("q", text="Quantity", anchor="w")
        self.results.heading("v", text="Value", anchor="w")
        self.results.column("q", width=280, anchor="w")
        self.results.column("v", width=380, anchor="w")
        self.results.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        self.results.bind("<Double-1>", self._copy_result_row)
        self.results.bind("<Control-c>", self._copy_result_row)
        Tooltip(self.results, "Double-click a row to copy its value")
        pw.add(mid, weight=4)

        # right: history
        right = ttk.Frame(pw, style="Card.TFrame")
        ttk.Label(right, text="History", style="Title.TLabel").pack(anchor="w", padx=10, pady=(12, 4))
        self.hist = tk.Listbox(right, activestyle="none", relief="flat", font=("Segoe UI", 9))
        self.style_text(self.hist)
        self.hist.pack(fill="both", expand=True, padx=10)
        self.hist.bind("<Double-1>", self._restore_history)
        Tooltip(self.hist, "Double-click to reload that calculation")
        hb = ttk.Frame(right)
        hb.pack(fill="x", padx=10, pady=8)
        ttk.Button(hb, text="Export CSV", command=self._export_history).pack(side="left")
        ttk.Button(hb, text="Clear", command=self._clear_history).pack(side="right")
        pw.add(right, weight=1)
        self._fill_tree()
        self.after(50, lambda: (pw.sashpos(0, 320), pw.sashpos(1, max(700, self.winfo_width() - 340))))

    def _fill_tree(self):
        self.tree.delete(*self.tree.get_children())
        hits = {c.id for c in search(self.search_var.get())}
        query = bool(self.search_var.get().strip())
        for cat, calcs in categories().items():
            shown = [c for c in calcs if c.id in hits]
            if not shown:
                continue
            node = self.tree.insert("", "end", text=cat, open=query or cat == "Quantum Mechanics")
            for c in shown:
                self.tree.insert(node, "end", iid=c.id, text=c.title)
        if query and len(hits) == 1:
            only = next(iter(hits))
            self.tree.selection_set(only)

    def _select_first(self):
        first = next(iter(REGISTRY))
        self.tree.selection_set(first)
        self.tree.see(first)

    def _on_tree_select(self, _=None):
        sel = self.tree.selection()
        if sel and sel[0] in REGISTRY and not (self.current and self.current.id == sel[0]):
            self._load_calculator(REGISTRY[sel[0]])

    def _save_current_inputs(self):
        if self.current:
            self.saved_inputs[self.current.id] = (
                {fw.field.key: fw.get() for fw in self.field_widgets},
                {fw.field.key: fw.unit() for fw in self.field_widgets if fw.unit()})

    def _load_calculator(self, calc, values=None, unit_values=None):
        self._save_current_inputs()
        self.current = calc
        for w in self.form.winfo_children():
            w.destroy()
        self.field_widgets = []
        self.title_lbl.configure(text=calc.title)
        self.formula_lbl.configure(text=calc.formula)
        self.desc_lbl.configure(text=calc.description)
        saved_vals, saved_units = self.saved_inputs.get(calc.id, ({}, {}))
        values = values if values is not None else saved_vals
        unit_values = unit_values if unit_values is not None else saved_units
        for i, f in enumerate(calc.fields):
            fw = FieldWidget(self, self.form, f, i)
            if f.key in values:
                fw.set(values[f.key])
            if fw.unit_box and f.key in unit_values:
                fw.unit_var.set(unit_values[f.key])
            self.field_widgets.append(fw)
        self.form.columnconfigure(1, weight=1)
        self.form_scroll.fit(max_height=320)
        self.results.delete(*self.results.get_children())
        self.last_results = []
        if self.field_widgets and self.field_widgets[0].field.kind != "choice":
            self.field_widgets[0].widget.focus_set()

    def _reset_form(self):
        if self.current:
            self.saved_inputs.pop(self.current.id, None)
            c, self.current = self.current, None
            self._load_calculator(c)

    def calculate(self):
        if self.nb.index(self.nb.select()) == 1:
            return self.draw_plot()
        if not self.current:
            return
        values = {fw.field.key: fw.get() for fw in self.field_widgets}
        unit_values = {fw.field.key: fw.unit() for fw in self.field_widgets if fw.unit()}
        try:
            results = self.current.run(values, unit_values)
        except (InputError, ValueError) as exc:
            messagebox.showerror("Check your inputs", str(exc), parent=self)
            self.set_status(f"Input problem: {exc}")
            return
        except (ArithmeticError, TypeError) as exc:
            messagebox.showerror("Calculation failed", f"{type(exc).__name__}: {exc}", parent=self)
            return
        self._last_inputs = (values, unit_values)
        self._show_results(results)

    def _show_results(self, results, log=True):
        self.last_results = results
        self.results.delete(*self.results.get_children())
        sig = int(self.sig.get() or 6)
        for r in results:
            self.results.insert("", "end", values=(r.label, fmt_result(r, sig)))
        if log and results:
            vals, us = self._last_inputs
            inputs = ", ".join(f"{k}={v}{(' ' + us[k]) if k in us else ''}" for k, v in vals.items()
                               if str(v).strip() and "\n" not in str(v))
            main = f"{results[0].label} = {fmt_result(results[0], sig)}"
            self.history.append((self.current.id, self.current.title, inputs, main, vals, us))
            self.hist.insert("end", f"{self.current.title}: {main}")
            self.hist.see("end")
            self.set_status(f"Done: {self.current.title}")

    def _results_text(self):
        sig = int(self.sig.get() or 6)
        lines = [self.current.title if self.current else ""]
        lines += [f"{r.label}: {fmt_result(r, sig)}" for r in self.last_results]
        return "\n".join(lines)

    def _copy(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.set_status("Copied to clipboard.")

    def _copy_results(self):
        if self.last_results:
            self._copy(self._results_text())

    def _copy_result_row(self, _=None):
        sel = self.results.selection()
        if sel:
            q, v = self.results.item(sel[0], "values")
            self._copy(v)

    def _restore_history(self, _=None):
        sel = self.hist.curselection()
        if not sel:
            return
        cid, _title, _inp, _main, vals, us = self.history[sel[0]]
        self.nb.select(0)
        self.search_var.set("")
        self.current = None
        self.tree.selection_set(cid)
        self._load_calculator(REGISTRY[cid], vals, us)
        self.calculate()

    def _export_history(self):
        if not self.history:
            messagebox.showinfo("Export", "Nothing to export yet.", parent=self)
            return
        fp = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")],
                                          title="Export history", parent=self)
        if not fp:
            return
        with open(fp, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["calculator", "inputs", "main result"])
            for _cid, title, inp, main, _v, _u in self.history:
                w.writerow([title, inp, main])
        self.set_status(f"Saved {fp}")

    def _clear_history(self):
        self.history.clear()
        self.hist.delete(0, "end")

    # ------------------------------------------------------------ plots tab
    def _build_plots_tab(self):
        tab = ttk.Frame(self.nb, style="Bg.TFrame")
        self.nb.add(tab, text="  Plots  ")
        if not HAVE_MPL:
            ttk.Label(tab, text="Plots need matplotlib.\n\nInstall it with:   pip install matplotlib\n"
                                "then restart the app.", style="Title.TLabel", justify="center").pack(expand=True)
            return
        pw = ttk.PanedWindow(tab, orient="horizontal")
        pw.pack(fill="both", expand=True)
        left = ttk.Frame(pw, style="Card.TFrame")
        self.plot_list = tk.Listbox(left, activestyle="none", relief="flat", exportselection=False, height=16)
        self.style_text(self.plot_list)
        self._plot_ids = list(PLOTS)
        for pid in self._plot_ids:
            self.plot_list.insert("end", PLOTS[pid].title)
        self.plot_list.pack(fill="x", padx=8, pady=8)
        self.plot_list.bind("<<ListboxSelect>>", lambda e: self._load_plot())
        self.plot_desc = ttk.Label(left, text="", style="Desc.TLabel", wraplength=330, justify="left")
        self.plot_desc.pack(anchor="w", padx=10)
        self.plot_form = ttk.Frame(left)
        self.plot_form.pack(fill="x", padx=4, pady=6)
        pb = ttk.Frame(left)
        pb.pack(fill="x", padx=10, pady=6)
        ttk.Button(pb, text="Draw  ⏎", style="Accent.TButton", command=self.draw_plot).pack(side="left")
        ttk.Button(pb, text="Save image…", command=self._save_plot).pack(side="left", padx=6)
        self.logy_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(pb, text="log y", variable=self.logy_var, command=self.draw_plot).pack(side="left", padx=6)
        pw.add(left, weight=1)

        right = ttk.Frame(pw, style="Card.TFrame")
        self.fig = MplFigure(figsize=(7, 5), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.mpl_canvas = FigureCanvasTkAgg(self.fig, master=right)
        self.mpl_canvas.get_tk_widget().pack(fill="both", expand=True)
        tb = NavigationToolbar2Tk(self.mpl_canvas, right, pack_toolbar=False)
        tb.update()
        tb.pack(fill="x")
        pw.add(right, weight=3)
        self.plot_fields = []
        self._last_plot = None
        self.plot_list.selection_set(0)
        self._load_plot()

    def _load_plot(self):
        sel = self.plot_list.curselection()
        if not sel:
            return
        p = PLOTS[self._plot_ids[sel[0]]]
        self.current_plot = p
        for w in self.plot_form.winfo_children():
            w.destroy()
        self.plot_desc.configure(text=p.description)
        self.plot_fields = [FieldWidget(self, self.plot_form, f, i) for i, f in enumerate(p.fields)]
        for fw in self.plot_fields:
            if fw.field.kind not in ("multiline", "choice"):
                fw.widget.unbind("<Return>")
                fw.widget.bind("<Return>", lambda e: self.draw_plot())
            if fw.field.kind == "multiline":
                fw.widget.configure(width=34, height=8)
            elif fw.field.kind != "choice":
                fw.widget.configure(width=24)
        self.plot_form.columnconfigure(1, weight=1)
        self.draw_plot()

    def draw_plot(self):
        if not HAVE_MPL or not getattr(self, "current_plot", None):
            return
        vals = {fw.field.key: fw.get() for fw in self.plot_fields}
        us = {fw.field.key: fw.unit() for fw in self.plot_fields if fw.unit()}
        try:
            fig = self.current_plot.run(vals, us)
        except (InputError, ValueError, ArithmeticError) as exc:
            messagebox.showerror("Can't draw that", str(exc), parent=self)
            return
        self._last_plot = fig
        self._draw_figure(fig)
        self.set_status(f"Plotted: {self.current_plot.title}")

    def _draw_figure(self, fig):
        t = self.t
        ax = self.ax
        ax.clear()
        self.fig.set_facecolor(t["card"])
        ax.set_facecolor(t["field"])
        for spine in ax.spines.values():
            spine.set_color(t["sub"])
        ax.tick_params(colors=t["fg"])
        ax.xaxis.label.set_color(t["fg"])
        ax.yaxis.label.set_color(t["fg"])
        for i, h in enumerate(fig.hlines):
            ax.axhline(h, color=t["sub"], lw=0.6, ls=":", alpha=0.7)
        for i, (label, xs, ys, style) in enumerate(fig.series):
            col = PLOT_COLORS[i % len(PLOT_COLORS)]
            if style == "points":
                ax.plot(xs, ys, "o", ms=5, color=col, label=label)
            elif style == "errorbar":
                ax.errorbar(xs, ys, yerr=(fig.yerr or {}).get(label), fmt="o", ms=5, color=col,
                            capsize=3, label=label)
            elif style == "dashed":
                ax.plot(xs, ys, "--", lw=1.4, color=col if i else t["sub"], label=label)
            else:
                ax.plot(xs, ys, lw=1.8, color=col, label=label)
        ax.set_xlabel(fig.xlabel)
        ax.set_ylabel(fig.ylabel)
        if self.logy_var.get():
            try:
                ax.set_yscale("log")
            except ValueError:
                pass
        ax.grid(True, color=t["border"], lw=0.6)
        if fig.series:
            leg = ax.legend(facecolor=t["card"], edgecolor=t["border"], fontsize=9)
            for txt in leg.get_texts():
                txt.set_color(t["fg"])
        self.fig.tight_layout()
        self.mpl_canvas.draw_idle()

    def _save_plot(self):
        fp = filedialog.asksaveasfilename(defaultextension=".png",
                                          filetypes=[("PNG", "*.png"), ("PDF", "*.pdf"), ("SVG", "*.svg")],
                                          title="Save plot", parent=self)
        if fp:
            self.fig.savefig(fp, dpi=200, facecolor=self.fig.get_facecolor())
            self.set_status(f"Saved {fp}")

    # ------------------------------------------------------------ unit converter tab
    def _build_units_tab(self):
        tab = ttk.Frame(self.nb)
        self.nb.add(tab, text="  Unit Converter  ")
        top = ttk.Frame(tab)
        top.pack(fill="x", padx=16, pady=16)
        ttk.Label(top, text="Quantity").grid(row=0, column=0, sticky="w")
        ttk.Label(top, text="Value").grid(row=0, column=1, sticky="w", padx=8)
        ttk.Label(top, text="Unit").grid(row=0, column=2, sticky="w")
        self.conv_dim = tk.StringVar(value="energy")
        dims = ttk.Combobox(top, textvariable=self.conv_dim, values=list(units.UNITS), state="readonly", width=18)
        dims.grid(row=1, column=0)
        self.conv_val = tk.StringVar(value="1")
        e = ttk.Entry(top, textvariable=self.conv_val, width=24)
        e.grid(row=1, column=1, padx=8)
        self.conv_unit = tk.StringVar(value="eV")
        self.conv_unit_box = ttk.Combobox(top, textvariable=self.conv_unit, state="readonly", width=12)
        self.conv_unit_box.grid(row=1, column=2)
        self.conv_table = ttk.Treeview(tab, columns=("unit", "value"), show="headings")
        self.conv_table.heading("unit", text="Unit", anchor="w")
        self.conv_table.heading("value", text="Value", anchor="w")
        self.conv_table.column("unit", width=160)
        self.conv_table.column("value", width=420)
        self.conv_table.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.conv_table.bind("<Double-1>", lambda e: self._copy_tree_value(self.conv_table, 1))

        def dim_changed(*_):
            us = units.units_for(self.conv_dim.get())
            self.conv_unit_box.configure(values=us)
            if self.conv_unit.get() not in us:
                self.conv_unit.set(us[0])
            refresh()

        def refresh(*_):
            self.conv_table.delete(*self.conv_table.get_children())
            dim = self.conv_dim.get()
            try:
                v = evaluate(self.conv_val.get())
                si = units.to_si(v, dim, self.conv_unit.get())
            except (ExpressionError, KeyError, ValueError):
                return
            sig = int(self.sig.get() or 6)
            for u in units.units_for(dim):
                out = units.from_si(si, dim, u)
                self.conv_table.insert("", "end", values=(u, f"{out:.{sig}g}"))

        self.conv_dim.trace_add("write", dim_changed)
        self.conv_val.trace_add("write", refresh)
        self.conv_unit.trace_add("write", refresh)
        dim_changed()
        ttk.Label(tab, text="Tip: energy also converts to cm⁻¹ and kJ/mol; mass includes MeV/c², u, m_e and M_sun. "
                            "Double-click a row to copy.", style="Desc.TLabel").pack(anchor="w", padx=16, pady=(0, 10))

    def _copy_tree_value(self, tree, col):
        sel = tree.selection()
        if sel:
            self._copy(str(tree.item(sel[0], "values")[col]))

    # ------------------------------------------------------------ constants tab
    def _build_constants_tab(self):
        tab = ttk.Frame(self.nb)
        self.nb.add(tab, text="  Constants  ")
        ttk.Label(tab, text="CODATA 2018 values. The name in the first column works inside any input box "
                            "(e.g. type 0.5*c or 3*m_e). Double-click to copy the value.",
                  style="Desc.TLabel").pack(anchor="w", padx=16, pady=(14, 6))
        tree = ttk.Treeview(tab, columns=("name", "value", "unit", "desc"), show="headings")
        for col, text, w in (("name", "Name", 100), ("value", "Value", 220), ("unit", "Unit", 120),
                             ("desc", "Description", 360)):
            tree.heading(col, text=text, anchor="w")
            tree.column(col, width=w, anchor="w")
        for name, (v, u, desc) in TABLE.items():
            tree.insert("", "end", values=(name, f"{v:.12g}", u, desc))
        tree.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        tree.bind("<Double-1>", lambda e: self._copy_tree_value(tree, 1))


def main():
    app = App()
    app.mainloop()
    return 0


if __name__ == "__main__":
    main()
