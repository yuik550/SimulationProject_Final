"""GUI for the simulation project. Run:  python main.py"""
import csv
import math
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import simulation as sim


def fmt(v):
    if isinstance(v, float):
        return f"{v:.4f}".rstrip("0").rstrip(".")
    return str(v)


def split(text):
    return [x.strip() for x in text.split(",") if x.strip()]


def number(text, name, kind=int):
    try:
        v = kind(text.strip())
    except ValueError:
        what = "a whole number" if kind is int else "a number"
        raise sim.InputError(f"{name}: please enter {what}.")
    if kind is float and not math.isfinite(v):
        raise sim.InputError(f"{name}: please enter a finite number.")
    return v


def int_values(text, name):
    return [number(x, name) for x in split(text)]


class ScrollFrame(ttk.Frame):
    def __init__(self, parent, width=390):
        super().__init__(parent)
        canvas = tk.Canvas(self, width=width, highlightthickness=0)
        bar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        self.body = ttk.Frame(canvas, padding=8)
        window = canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
        canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        def wheel(e):
            if self.body.winfo_height() > canvas.winfo_height():
                step = -1 if (e.num == 4 or e.delta > 0) else 1
                canvas.yview_scroll(step * 2, "units")

        events = ("<MouseWheel>", "<Button-4>", "<Button-5>")
        self.bind("<Enter>", lambda _: [canvas.bind_all(ev, wheel) for ev in events])
        self.bind("<Leave>", lambda _: [canvas.unbind_all(ev) for ev in events])


def field(parent, label, default):
    row = ttk.Frame(parent)
    row.pack(fill="x", pady=2)
    ttk.Label(row, text=label, width=30).pack(side="left")
    var = tk.StringVar(value=default)
    ttk.Entry(row, textvariable=var, width=12).pack(side="left", fill="x", expand=True)
    return var


class DistInput(ttk.LabelFrame):
    """Values + choice of equal / different probabilities."""

    def __init__(self, parent, title, values, probs, show_values=True):
        super().__init__(parent, text=title, padding=6)
        self.pack(fill="x", pady=4)
        self.title = title
        self.values = tk.StringVar(value=values)
        self.probs = tk.StringVar(value=probs)
        self.mode = tk.StringVar(value="different")
        if show_values:
            ttk.Label(self, text="Values (comma separated):").pack(anchor="w")
            ttk.Entry(self, textvariable=self.values).pack(fill="x")
        row = ttk.Frame(self)
        row.pack(anchor="w", pady=2)
        for text, v in (("Equal probabilities", "equal"), ("Different probabilities", "different")):
            ttk.Radiobutton(row, text=text, value=v, variable=self.mode,
                            command=self.toggle).pack(side="left", padx=(0, 8))
        ttk.Label(self, text="Probabilities (same order, sum = 1):").pack(anchor="w")
        self.entry = ttk.Entry(self, textvariable=self.probs)
        self.entry.pack(fill="x")

    def toggle(self):
        self.entry.configure(state="disabled" if self.mode.get() == "equal" else "normal")

    def build(self, values=None, name=None):
        name = name or self.title
        if values is None:
            values = int_values(self.values.get(), name)
        probs = None if self.mode.get() == "equal" else split(self.probs.get())
        return sim.Distribution(name, values, probs)


def make_table(parent, columns, rows, height=10):
    frame = ttk.Frame(parent)
    ids = [str(i) for i in range(len(columns))]
    tree = ttk.Treeview(frame, columns=ids, show="headings", height=height)
    ybar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    xbar = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
    for i, name in enumerate(columns):
        longest = max([len(name)] + [len(fmt(r[i])) for r in rows[:3000]])
        tree.heading(ids[i], text=name)
        tree.column(ids[i], width=min(max(75, longest * 8 + 20), 900), anchor="center", stretch=False)
    for r in rows:
        tree.insert("", "end", values=[fmt(v) for v in r])
    tree.grid(row=0, column=0, sticky="nsew")
    ybar.grid(row=0, column=1, sticky="ns")
    xbar.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    return frame


class ModelTab(ttk.Frame):
    title = ""

    def __init__(self, parent):
        super().__init__(parent)
        self.result = None
        left = ScrollFrame(self)
        left.pack(side="left", fill="y")
        self.form = left.body
        right = ttk.Frame(self, padding=6)
        right.pack(side="left", fill="both", expand=True)

        self.build_inputs()
        self.seed = field(self.form, "Random seed (optional)", "")
        ttk.Button(self.form, text="Run Simulation", command=self.run).pack(fill="x", pady=(8, 3))
        ttk.Button(self.form, text="Export results to CSV", command=self.export).pack(fill="x")

        self.output = ttk.Notebook(right)
        self.output.pack(fill="both", expand=True)
        self.dist_page = ScrollFrame(self.output, width=500)
        self.sim_page = ttk.Frame(self.output)
        self.measure_page = ttk.Frame(self.output)
        self.output.add(self.dist_page, text="Distribution Tables")
        self.output.add(self.sim_page, text="Simulation Table")
        self.output.add(self.measure_page, text="Performance Measures")

    def get_seed(self):
        text = self.seed.get().strip()
        return None if not text else number(text, "Random seed")

    def run(self):
        try:
            result = self.simulate()
        except sim.InputError as e:
            messagebox.showerror("Invalid input", str(e))
            return
        self.show(result)

    def show(self, result):
        self.result = result
        for page in (self.dist_page.body, self.sim_page, self.measure_page):
            for child in page.winfo_children():
                child.destroy()
        for name, cols, rows in result.distribution_tables:
            ttk.Label(self.dist_page.body, text=name, font=("TkDefaultFont", 11, "bold")).pack(anchor="w", pady=(8, 2))
            make_table(self.dist_page.body, cols, rows, height=min(len(rows), 12)).pack(fill="x")
        make_table(self.sim_page, result.columns, result.rows).pack(fill="both", expand=True)
        make_table(self.measure_page, ["Performance Measure", "Value"],
                   [list(m) for m in result.measures]).pack(fill="both", expand=True)
        self.output.select(self.sim_page)

    def export(self):
        if not self.result:
            messagebox.showinfo("Export", "Run the simulation first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            write_csv(path, self.result)
        except OSError as e:
            messagebox.showerror("Export failed", str(e))


def write_csv(path, result):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        for name, cols, rows in result.distribution_tables:
            w.writerows([[name], cols, *rows, []])
        w.writerows([["Simulation Table"], result.columns, *result.rows, []])
        w.writerows([["Performance Measures"], *result.measures])


class SingleTab(ModelTab):
    title = "Single-Server"

    def build_inputs(self):
        self.n = field(self.form, "Number of customers", "20")
        self.ia = DistInput(self.form, "Interarrival time", "1,2,3,4,5,6,7,8",
                            "0.125,0.125,0.125,0.125,0.125,0.125,0.125,0.125")
        self.st = DistInput(self.form, "Service time", "1,2,3,4,5,6", "0.10,0.20,0.30,0.25,0.10,0.05")

    def simulate(self):
        return sim.simulate_single_server(number(self.n.get(), "Number of customers"),
                                          self.ia.build(), self.st.build(), self.get_seed())


class MultiTab(ModelTab):
    title = "Multi-Server"
    DEFAULTS = [("2,3,4,5", "0.30,0.28,0.25,0.17"), ("3,4,5,6", "0.35,0.25,0.20,0.20")]

    def build_inputs(self):
        self.n = field(self.form, "Number of customers", "15")
        self.ia = DistInput(self.form, "Interarrival time", "1,2,3,4", "0.25,0.40,0.20,0.15")
        row = ttk.Frame(self.form)
        row.pack(fill="x", pady=2)
        ttk.Label(row, text="Number of servers (2-10)", width=30).pack(side="left")
        self.count = tk.StringVar(value="2")
        ttk.Spinbox(row, from_=2, to=10, textvariable=self.count, width=6,
                    command=self.update_servers).pack(side="left")
        ttk.Button(row, text="Apply", command=self.apply).pack(side="left", padx=4)
        self.server_frame = ttk.Frame(self.form)
        self.server_frame.pack(fill="x")
        self.servers = []
        self.update_servers()

    def update_servers(self):
        """Match the server boxes to the count. Returns False if the count is invalid."""
        try:
            k = int(self.count.get())
        except ValueError:
            return False
        if not 2 <= k <= 10:
            return False
        while len(self.servers) > k:
            self.servers.pop().destroy()
        while len(self.servers) < k:
            i = len(self.servers)
            values, probs = self.DEFAULTS[min(i, 1)]
            self.servers.append(DistInput(self.server_frame, f"Server {i + 1} service time", values, probs))
        return True

    def apply(self):
        if not self.update_servers():
            messagebox.showerror("Invalid input", "Number of servers must be between 2 and 10.")

    def simulate(self):
        if not self.update_servers():
            raise sim.InputError("Number of servers must be between 2 and 10.")
        return sim.simulate_multi_server(number(self.n.get(), "Number of customers"), self.ia.build(),
                                         [s.build() for s in self.servers], self.get_seed())


class InventoryTab(ModelTab):
    title = "Inventory"

    def build_inputs(self):
        f = self.form
        self.days = field(f, "Number of days", "28")
        self.m = field(f, "Reorder threshold (M)", "6")
        self.period = field(f, "Review period in days (N)", "7")
        self.begin = field(f, "Beginning inventory", "12")
        self.q0 = field(f, "Fixed order quantity", "10")
        self.a0 = field(f, "Initial pending order arrival after days (0 = none)", "0")
        self.h = field(f, "Holding cost / unit / day", "1")
        self.s = field(f, "Shortage cost / unit / day", "2")
        self.o = field(f, "Ordering cost / order", "10")
        self.demand = DistInput(f, "Daily demand", "0,1,2,3,4", "0.33,0.25,0.20,0.12,0.10")
        self.lead = DistInput(f, "Lead time (days)", "1,2,3", "0.30,0.50,0.20")

    def simulate(self):
        ints = [number(v.get(), n) for v, n in (
            (self.days, "Number of days"), (self.m, "Maximum level"), (self.period, "Review period"),
            (self.begin, "Beginning inventory"), (self.q0, "Initial order quantity"),
            (self.a0, "Initial order arrival"))]
        costs = [number(v.get(), n, float) for v, n in (
            (self.h, "Holding cost"), (self.s, "Shortage cost"), (self.o, "Ordering cost"))]
        return sim.simulate_inventory(*ints, self.demand.build(), self.lead.build(), *costs,
                                      seed=self.get_seed())


class NewspaperTab(ModelTab):
    title = "Newspaper Seller"

    def build_inputs(self):
        f = self.form
        self.days = field(f, "Number of days", "20")
        self.q = field(f, "Newspapers purchased per day", "70")
        self.cost = field(f, "Cost per paper", "0.33")
        self.price = field(f, "Selling price per paper", "0.50")
        self.scrap = field(f, "Scrap value per paper", "0.05")
        self.lost = field(f, "Lost profit per unmet demand", "0.17")
        self.types = DistInput(f, "Day type (Good, Fair, Poor)", "", "0.35,0.45,0.20", show_values=False)
        self.values = field(f, "Demand values", "40,50,60,70,80,90,100")
        self.good = DistInput(f, "Demand on Good days", "", "0.03,0.05,0.15,0.20,0.35,0.15,0.07", False)
        self.fair = DistInput(f, "Demand on Fair days", "", "0.10,0.18,0.40,0.20,0.08,0.04,0.00", False)
        self.poor = DistInput(f, "Demand on Poor days", "", "0.44,0.22,0.16,0.12,0.06,0.00,0.00", False)

    def simulate(self):
        values = int_values(self.values.get(), "Demand values")
        money = [number(v.get(), n, float) for v, n in (
            (self.cost, "Cost"), (self.price, "Selling price"), (self.scrap, "Scrap value"),
            (self.lost, "Lost profit"))]
        types = self.types.build(["Good", "Fair", "Poor"], "Day type")
        demands = {k: w.build(values, f"Demand ({k} day)") for k, w in
                   (("Good", self.good), ("Fair", self.fair), ("Poor", self.poor))}
        return sim.simulate_newspaper(number(self.days.get(), "Number of days"),
                                      number(self.q.get(), "Newspapers purchased"),
                                      *money, types, demands, self.get_seed())


class EventTab(ModelTab):
    title = "Event Scheduling"

    def build_inputs(self):
        self.stop = field(self.form, "Stopping time (TE)", "60")
        self.k = field(self.form, "Number of servers", "1")
        self.ia = DistInput(self.form, "Interarrival time", "1,2,3,4,5,6,7,8",
                            "0.125,0.125,0.125,0.125,0.125,0.125,0.125,0.125")
        self.st = DistInput(self.form, "Service time", "1,2,3,4,5,6", "0.10,0.20,0.30,0.25,0.10,0.05")

    def simulate(self):
        return sim.simulate_event_scheduling(number(self.stop.get(), "Stopping time"), self.ia.build(),
                                             self.st.build(), number(self.k.get(), "Number of servers"),
                                             self.get_seed())


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simulation Models")
        self.geometry("1200x720")
        self.minsize(900, 550)
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        ttk.Label(self, text="Select a simulation model", font=("TkDefaultFont", 14, "bold"),
                  padding=8).pack(anchor="w")
        self.book = ttk.Notebook(self)
        self.book.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.tabs = [cls(self.book) for cls in (SingleTab, MultiTab, InventoryTab, NewspaperTab, EventTab)]
        for i, tab in enumerate(self.tabs, 1):
            self.book.add(tab, text=f"{i}. {tab.title}")


if __name__ == "__main__":
    App().mainloop()
