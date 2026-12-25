"""Shared infrastructure for the CanSat board SPICE simulations.

Environment : KiCad-bundled ngspice 47 (ngspice.dll), driven through the
              PySpice 1.5 shared-library bridge (low-level API).
Inputs      : simulation/inputs/cansat_kicad.net  (kicad-cli netlist export,
              format "E", Eeschema 10.0.9) -- single source of truth for all
              component values and pin/net connectivity.
Models      : generic/ideal where no vendor model exists (user-authorized).
              See simulation/summary.md section 4 for model coverage.

Run with:  C:/Users/Deep/AppData/Local/Python/pythoncore-3.15-64/python.exe
"""
import os
import re
import sys
import datetime

# ---------------------------------------------------------------- environment
_KICAD_BIN = r"D:\00ddk\00EDA PCB\bin"
_SCRATCH = r"C:\Users\Deep\AppData\Local\agent-eda\cache\scratch"
PROJECT = r"D:\eda_projects\cansat"
SIM_DIR = os.path.join(PROJECT, "simulation")
INPUT_NETLIST = os.path.join(SIM_DIR, "inputs", "cansat_kicad.net")


def setup_env():
    os.environ["PATH"] = _KICAD_BIN + os.pathsep + os.environ.get("PATH", "")
    os.environ["NGSPICE_LIBRARY_PATH"] = os.path.join(_KICAD_BIN, "ngspice.dll")
    os.environ["SPICE_LIB_DIR"] = os.path.join(_SCRATCH, "ngspice_home")


setup_env()

from PySpice.Spice.NgSpice.Shared import NgSpiceShared, ffi  # noqa: E402
import numpy as np  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTS_DIR = os.path.join(SIM_DIR, "results")
PLOTS_DIR = os.path.join(SIM_DIR, "plots")
NETLISTS_DIR = os.path.join(SIM_DIR, "netlists")
LOGS_DIR = os.path.join(SIM_DIR, "logs")
for d in (RESULTS_DIR, PLOTS_DIR, NETLISTS_DIR, LOGS_DIR):
    os.makedirs(d, exist_ok=True)

# ------------------------------------------------------------- value parsing
_UNIT_MULT = [
    # (suffix, multiplier) -- longest / most specific first
    ("megohms", 1e6), ("megohm", 1e6), ("megs", 1e6), ("meg", 1e6), ("mega", 1e6),
    ("kohms", 1e3), ("kohm", 1e3), ("kilo", 1e3),
    ("ohms", 1.0), ("ohm", 1.0),
    ("pf", 1e-12), ("nf", 1e-9), ("uf", 1e-6), ("uh", 1e-6), ("mh", 1e-3),
    ("p", 1e-12), ("n", 1e-9), ("u", 1e-6), ("\u00b5", 1e-6),
    ("k", 1e3), ("m", 1e-3), ("r", 1.0), ("h", 1.0), ("f", 1.0),
    ("", 1.0),
]


def parse_value(ref, raw):
    """Parse a KiCad value string ('10uF', '680K', '1M', '73.2k') to a float.

    Raises ValueError for anything unparseable -- fail loudly, never guess.
    """
    s = str(raw).strip()
    m = re.match(r"^([0-9]*\.?[0-9]+)\s*([A-Za-z\u00b5\u03bc]*)", s)
    if not m:
        raise ValueError("%s: cannot parse value %r" % (ref, raw))
    num = float(m.group(1))
    unit_raw = m.group(2).strip()
    # trailing annotations (e.g. voltage rating "100uF 10V") are accepted and
    # ignored; anything else is an error -- never guess.
    rest = s[m.end():].strip()
    if rest and not re.match(r"^[0-9]*\.?[0-9]*[vV]$", rest):
        raise ValueError("%s: unexpected trailing text %r in %r" % (ref, rest, raw))
    # KiCad convention: bare uppercase "M" = mega (e.g. "1M" = 1 Mohm);
    # lowercase "m" = milli (e.g. "1mF"). Never conflate them.
    if unit_raw == "M":
        return num * 1e6
    unit = unit_raw.lower()
    for suffix, mult in _UNIT_MULT:
        if unit == suffix:
            return num * mult
    raise ValueError("%s: unknown unit %r in %r" % (ref, unit, raw))


def fmt_spice(x):
    """Format a float for an ngspice netlist using ngspice-native suffixes.

    NB: ngspice 'M' = milli, 'meg'/'Meg' = mega. Never emit bare 'M'.
    """
    for lim, lab in ((1e6, "Meg"), (1e3, "k"), (1.0, ""), (1e-3, "m"),
                     (1e-6, "u"), (1e-9, "n"), (1e-12, "p")):
        if abs(x) >= lim * 0.999999:
            return ("%g" % (x / lim)) + lab
    return "%g" % x


# ------------------------------------------------------------- netlist parse
class NetlistData:
    def __init__(self, path):
        self.path = path
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        self.comps = {}          # ref -> raw value string
        self.nets = {}           # net name -> [(ref, pin)]
        self._parse(text)
        self.values = {}         # ref -> parsed float (raises if unknown unit)
        for ref, raw in self.comps.items():
            try:
                self.values[ref] = parse_value(ref, raw)
            except ValueError:
                pass  # only refs we actually query must parse
        self.pins = {}           # ref -> [(net, pin)]
        for net, nodes in self.nets.items():
            for ref, pin in nodes:
                self.pins.setdefault(ref, []).append((net, pin))

    def _parse(self, text):
        # components: (comp (ref "X") (value "Y") ...)
        for m in re.finditer(
                r"\(comp\s*\r?\n?\s*\(ref\s+\"([^\"]+)\"\)\s*\r?\n?\s*\(value\s+\"([^\"]*)\"\)",
                text):
            self.comps[m.group(1)] = m.group(2)
        # nets: scan each "(net ...)" block with a paren-depth counter (format
        # "E" quotes the net code; blocks are multi-line, nodes nested deeper).
        idx = 0
        while True:
            start = text.find("(net", idx)
            if start < 0:
                break
            idx = start + 4
            nxt = text[start + 4:start + 5]
            if nxt not in (" ", "\n", "\r", "\t"):
                continue  # e.g. (net_class / (netlabel -- not a net definition
            depth = 0
            i = start
            in_str = False
            while i < len(text):
                ch = text[i]
                if in_str:
                    if ch == '"':
                        in_str = False
                else:
                    if ch == '"':
                        in_str = True
                    elif ch == "(":
                        depth += 1
                    elif ch == ")":
                        depth -= 1
                        if depth == 0:
                            break
                i += 1
            block = text[start:i + 1]
            mname = re.search(r"\(name\s+\"([^\"]+)\"", block)
            if mname:
                nodes = re.findall(
                    r"\(node\s+\(ref\s+\"([^\"]+)\"\)\s+\(pin\s+\"([^\"]+)\"\)",
                    block)
                self.nets[mname.group(1)] = nodes

    def value(self, ref):
        """Parsed value or raise (used for every ref a simulation depends on)."""
        if ref not in self.comps:
            raise KeyError("%s: ref not found in netlist export" % ref)
        try:
            return self.values[ref]
        except KeyError:
            self.values[ref] = parse_value(ref, self.comps[ref])
            return self.values[ref]

    def raw(self, ref):
        return self.comps[ref]

    def check(self, ref, pin, net):
        """Connectivity assertion: (ref, pin) must be on `net`."""
        return (ref, pin) in self.nets.get(net, [])

    def net_pins(self, net):
        return list(self.nets.get(net, []))


# ---------------------------------------------------------------- ngspice run
class SimRunner:
    """Runs one or more hand-written ngspice netlists through ngspice 47."""

    def __init__(self):
        self.inst = NgSpiceShared.new_instance()
        self.run_count = 0

    def run(self, netlist_text, name, save_cir=True):
        """Load + run a netlist; return (plot_name, {vector: np.array}).

        The .cir is saved to simulation/netlists/ and the ngspice stdout log
        to simulation/logs/ so every run is reproducible and inspectable.
        """
        if save_cir:
            with open(os.path.join(NETLISTS_DIR, name + ".cir"), "w",
                      encoding="utf-8") as f:
                f.write(netlist_text)
        self.inst.load_circuit(netlist_text)
        self.inst.run()
        self.run_count += 1
        with open(os.path.join(LOGS_DIR, "%s_%02d.log" % (name, self.run_count)),
                  "w", encoding="utf-8") as f:
            f.write("== %s ==\n" % datetime.datetime.now().isoformat())
            f.write(netlist_text)
            f.write("\n== ngspice stdout ==\n")
            f.write(self.inst.stdout or "(empty)")
            f.write("\n")
        return self.inst.last_plot, self._vectors(self.inst.last_plot)

    def _vectors(self, plot_name):
        c = self.inst._ngspice_shared
        out = {}
        allv = c.ngSpice_AllVecs(plot_name.encode("utf-8"))
        i = 0
        while allv[i] != ffi.NULL:
            vname = ffi.string(allv[i]).decode("utf-8")
            info = c.ngGet_Vec_Info(
                ("%s.%s" % (plot_name, vname)).encode("utf-8"))
            n = info.v_length
            if info.v_compdata == ffi.NULL:
                arr = np.frombuffer(
                    ffi.buffer(info.v_realdata, n * 8), dtype=np.float64).copy()
            else:
                arr = np.array([info.v_compdata[k].cx_real for k in range(n)])
            out[vname] = arr
            i += 1
        return out

    def destroy(self):
        try:
            self.inst.destroy()
        except Exception:
            pass


# ------------------------------------------------------------ measurement IO
def cross_up(t, v, level, i0=0):
    """Interpolated time of the first rising crossing of `level` (from i0)."""
    for i in range(i0, len(v) - 1):
        if v[i] < level <= v[i + 1]:
            frac = (level - v[i]) / (v[i + 1] - v[i])
            return t[i] + frac * (t[i + 1] - t[i])
    return None


def cross_down(t, v, level, i0=0):
    for i in range(i0, len(v) - 1):
        if v[i] > level >= v[i + 1]:
            frac = (v[i] - level) / (v[i] - v[i + 1])
            return t[i] + frac * (t[i + 1] - t[i])
    return None


def window_mean(t, v, t0, t1):
    m = (t >= t0) & (t <= t1)
    return float(np.mean(v[m])) if m.any() else float("nan")


def window_argmin(t, v, t0, t1):
    m = (t >= t0) & (t <= t1)
    idx = np.where(m)[0]
    if len(idx) == 0:
        return None, float("nan")
    j = idx[int(np.argmin(v[idx]))]
    return float(t[j]), float(v[j])


def save_csv(path, header_lines, columns):
    """columns: list of (name, np.array). All arrays same length."""
    with open(path, "w", encoding="utf-8", newline="") as f:
        for line in header_lines:
            f.write("# %s\n" % line)
        names = [c[0] for c in columns]
        f.write(",".join(names) + "\n")
        data = np.column_stack([c[1] for c in columns])
        np.savetxt(f, data, delimiter=",", fmt="%.9g")


def style_plot():
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 150, "font.size": 10,
        "axes.grid": True, "grid.alpha": 0.35,
        "axes.spines.top": False, "axes.spines.right": False,
    })


def model_note(ax, text):
    ax.annotate(text, xy=(0.0, -0.22), xycoords="axes fraction",
                fontsize=8, style="italic", color="0.35")
