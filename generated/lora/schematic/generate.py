#!/usr/bin/env python3
"""CanSat LoRa sheet (E22-900M22S). Writes a KiCad schematic using only the standard library.
Signal and rail names are read from the finished MCU sheet so the sheets join up later."""
import os
import re
import subprocess
import sys
import tempfile
import uuid

# ---- settings -------------------------------------------------------------
PROJECT = r"D:\eda_projects\cansat"
SYMBOLS = r"D:\00ddk\00EDA PCB\share\kicad\symbols"
# If the script cannot work out a name, type it here, e.g. {"NSS": "LORA_CS"}
OVERRIDE = {}
# ---------------------------------------------------------------------------

SIGNALS = {"NSS": ("NSS", "CS"), "SCK": ("SCK", "CLK"), "MISO": ("MISO",), "MOSI": ("MOSI",),
           "DIO1": ("DIO1",), "BUSY": ("BUSY",), "NRST": ("NRST", "RST", "RESET"), "RXEN": ("RXEN",)}
RADIO = ("LORA", "E22", "SX12", "RADIO")


def parse(text):
    """Minimal S-expression reader. Quoted strings keep their quotes."""
    stack = [[]]
    for tok in re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+', text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(tok)
    return stack[0][0]


def dump(node):
    return "(" + " ".join(dump(n) for n in node) + ")" if isinstance(node, list) else node


def unq(s):
    return s[1:-1] if s.startswith('"') else s


def kids(node, key):
    return [n for n in node if isinstance(n, list) and n and n[0] == key]


def walk(node, key):
    for n in node:
        if isinstance(n, list):
            if n and n[0] == key:
                yield n
            yield from walk(n, key)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def one(node, key):
    found = kids(node, key)
    return unq(found[0][1]) if found else ""


# ---- MCU sheet ------------------------------------------------------------
def mcu_nets():
    sch = os.path.join(PROJECT, "generated", "mcu", "schematic", "schematic.kicad_sch")
    if not os.path.exists(sch):
        sys.exit("STOP: MCU schematic not found: " + sch)
    out = os.path.join(tempfile.mkdtemp(), "mcu.net")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "-o", out, sch], check=True)
    return read_netlist(parse(read(out)))


def read_netlist(tree):
    mcu = [one(c, "ref") for c in walk(tree, "comp") if "STM32" in one(c, "value").upper()]
    if not mcu:
        sys.exit("STOP: no STM32 found in the MCU netlist.")
    nets = []
    for net in walk(tree, "net"):
        nodes = [(one(n, "ref"), one(n, "pinfunction")) for n in kids(net, "node")]
        funcs = [f for r, f in nodes if r == mcu[0]]
        if funcs:
            nets.append((one(net, "name").lstrip("/"), funcs, [r for r, _ in nodes]))
    return nets


def pick_names(nets):
    names, problems = {}, []
    for sig, words in SIGNALS.items():
        if sig in OVERRIDE:
            names[sig] = OVERRIDE[sig]
            continue
        hits = []
        for name, _, _ in nets:
            up = name.upper()
            parts = re.split(r"[^A-Z0-9]+", up)
            radio = any(w in up for w in RADIO) or "LR" in parts
            if radio and any(p.endswith(w) for p in parts for w in words):
                hits.append(name)
        if sig == "RXEN" and not hits:
            hits = [n for n, funcs, _ in nets if any(re.match(r"PA1(\D|$)", f) for f in funcs)
                    and not n.startswith("unconnected")]
        if len(hits) == 1:
            names[sig] = hits[0]
        else:
            problems.append(f"{sig}: found {hits or 'nothing'}")
    for rail, prefix, fallback in (("3V3", "VDD", "+3V3"), ("GND", "VSS", "GND")):
        hits = [n for n, funcs, _ in nets
                if any(f.upper().startswith(prefix) and not f.upper().startswith(prefix + "A") for f in funcs)]
        names[rail] = OVERRIDE.get(rail, hits[0] if hits else fallback)
    if problems:
        print("STOP: could not match some signals. Nothing was written.")
        print("\n".join(problems))
        print("\nMCU nets (send me this list):")
        for name, funcs, _ in nets:
            if not name.startswith("unconnected"):
                print(f"  {', '.join(funcs):12} {name}")
        sys.exit(1)
    return names


# ---- symbol libraries -----------------------------------------------------
def load_symbol(lib, name):
    if lib == "CanSat":
        paths = [os.path.join(PROJECT, "lib", "CanSat.kicad_sym")]
    else:
        paths = [os.path.join(SYMBOLS, lib + ".kicad_sym"),
                 os.path.join(SYMBOLS, lib + ".kicad_symdir", name + ".kicad_sym")]
    for p in paths:
        if os.path.exists(p):
            for s in kids(parse(read(p)), "symbol"):
                if unq(s[1]) == name:
                    if kids(s, "extends"):
                        sys.exit(f"STOP: {lib}:{name} is a derived symbol.")
                    return s
    sys.exit(f"STOP: symbol {lib}:{name} not found in {paths}")


def pins_of(sym):
    pins = {}
    for p in walk(sym, "pin"):
        num = one(p, "number")
        at = kids(p, "at")
        if num and at:
            a = at[0]
            pins[num] = (float(a[1]), float(a[2]), int(float(a[3])) if len(a) > 3 else 0)
    return pins


# ---- schematic ------------------------------------------------------------
class Sheet:
    def __init__(self):
        self.root = str(uuid.uuid4())
        self.libs, self.items, self.labels = {}, [], set()

    def q(self, s):
        return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'

    def place(self, lib, name, ref, value, x, y, footprint, nets, dnp=False):
        sym = load_symbol(lib, name)
        full = f"{lib}:{name}"
        self.libs[full] = ["symbol", self.q(full)] + sym[2:]
        pins = pins_of(sym)
        if set(pins) != set(nets):
            sys.exit(f"STOP: {full} has pins {sorted(pins)} but the script expects {sorted(nets)}.")
        x, y = round(x / 1.27) * 1.27, round(y / 1.27) * 1.27

        def prop(key, val, dy, hide=False):
            h = " (hide yes)" if hide else ""
            return (f'(property {self.q(key)} {self.q(val)} (at {x:.2f} {y + dy:.2f} 0)'
                    f' (effects (font (size 1.27 1.27)){h}))')

        up = max(p[1] for p in pins.values()) + 5.08
        flag = ref.startswith("#")
        self.items.append(
            f'(symbol (lib_id {self.q(full)}) (at {x:.2f} {y:.2f} 0) (unit 1) (exclude_from_sim no)'
            f' (in_bom {"no" if flag else "yes"}) (on_board yes) (dnp {"yes" if dnp else "no"})'
            f' (uuid "{uuid.uuid4()}") {prop("Reference", ref, -up, flag)} {prop("Value", value, up)}'
            f' {prop("Footprint", footprint, 0, True)}'
            f' (instances (project "schematic" (path "/{self.root}" (reference {self.q(ref)}) (unit 1)))))')

        for num, (px, py, ang) in pins.items():
            net = nets[num]
            sx, sy = x + px, y - py
            key = (round(sx, 2), round(sy, 2), net)
            if key in self.labels:
                continue
            self.labels.add(key)
            rot, just = {0: (180, "right"), 180: (0, "left"), 90: (270, "right"), 270: (90, "left")}[ang % 360]
            self.items.append(
                f'(global_label {self.q(net)} (shape passive) (at {sx:.2f} {sy:.2f} {rot})'
                f' (effects (font (size 1.27 1.27)) (justify {just})) (uuid "{uuid.uuid4()}"))')

    def note(self, text, x, y):
        self.items.append(f'(text {self.q(text)} (exclude_from_sim no) (at {x} {y} 0)'
                          f' (effects (font (size 1.5 1.5)) (justify left)) (uuid "{uuid.uuid4()}"))')

    def text(self):
        libs = "\n".join(dump(s) for s in self.libs.values())
        return ('(kicad_sch (version 20250114) (generator "cansat_gen") (generator_version "9.0")\n'
                f'(uuid "{self.root}") (paper "A4")\n(title_block (title "CanSat - LoRa radio"))\n'
                f'(lib_symbols\n{libs}\n)\n' + "\n".join(self.items) +
                '\n(sheet_instances (path "/" (page "1"))))\n')


def build(n, has_pullup):
    s = Sheet()
    v, g = n["3V3"], n["GND"]
    e22 = {str(i): g for i in (1, 2, 3, 4, 5, 10, 11, 12, 20, 22)}
    e22.update({"6": n["RXEN"], "7": "LORA_TXEN", "8": "LORA_TXEN", "9": v, "13": n["DIO1"],
                "14": n["BUSY"], "15": n["NRST"], "16": n["MISO"], "17": n["MOSI"], "18": n["SCK"],
                "19": n["NSS"], "21": "LORA_ANT_MOD"})
    s.place("CanSat", "E22-900M22S", "U301", "E22-900M22S", 101.6, 101.6, "CanSat:E22-900M22S", e22)

    c0402 = "Capacitor_SMD:C_0603_1608Metric"
    s.place("Device", "C", "C301", "100nF", 50.8, 160.02, c0402, {"1": v, "2": g})
    s.place("Device", "C", "C302", "10uF", 73.66, 160.02, "Capacitor_SMD:C_0805_2012Metric", {"1": v, "2": g})
    s.place("Device", "C", "C303", "100uF 10V", 96.52, 160.02, "Capacitor_SMD:C_1210_3225Metric", {"1": v, "2": g})

    r = "Resistor_SMD:R_0603_1608Metric"
    if not has_pullup:
        s.place("Device", "R", "R301", "10k", 50.8, 101.6, r, {"1": v, "2": n["NSS"]})
    # Antenna: series 0R with two unfitted shunt pads for later tuning
    s.place("Device", "R", "R302", "0R", 165.1, 101.6, r, {"1": "LORA_ANT_MOD", "2": "LORA_ANT"})
    s.place("Device", "C", "C304", "DNP", 152.4, 129.54, c0402, {"1": "LORA_ANT_MOD", "2": g}, dnp=True)
    s.place("Device", "C", "C305", "DNP", 177.8, 129.54, c0402, {"1": "LORA_ANT", "2": g}, dnp=True)
    s.place("Connector", "Conn_Coaxial", "J301", "U.FL antenna", 205.74, 101.6,
            "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical", {"1": "LORA_ANT", "2": g})

    # For checking this sheet on its own; remove when the sheets are joined
    s.place("power", "PWR_FLAG", "#FLG301", "PWR_FLAG", 139.7, 160.02, "", {"1": v})
    s.place("power", "PWR_FLAG", "#FLG302", "PWR_FLAG", 165.1, 160.02, "", {"1": g})

    s.note("DIO2 drives TXEN (set in firmware). RXEN is driven by the MCU.", 25.4, 35.56)
    s.note("Never transmit without an antenna fitted.", 25.4, 40.64)
    return s.text()


def main():
    nets = mcu_nets()
    names = pick_names(nets); [print("CHECK", f, r) for n, f, r in nets if n.startswith("Net-(U1")]
    has_pullup = any(any(x.startswith("PA4") for x in funcs) and any(re.match(r"R\d", r) for r in refs)
                     for name, funcs, refs in nets)
    text = build(names, has_pullup)

    out = os.path.join(PROJECT, "generated", "lora", "schematic")
    os.makedirs(out, exist_ok=True)
    sch = os.path.join(out, "schematic.kicad_sch")
    lib = PROJECT.replace("\\", "/") + "/lib/"
    files = {
        sch: text,
        os.path.join(out, "schematic.kicad_pro"): "{}\n",
        os.path.join(out, "sym-lib-table"):
            f'(sym_lib_table (version 7) (lib (name "CanSat")(type "KiCad")(uri "{lib}CanSat.kicad_sym")(options "")(descr "")))\n',
        os.path.join(out, "fp-lib-table"):
            f'(fp_lib_table (version 7) (lib (name "CanSat")(type "KiCad")(uri "{lib}CanSat.pretty")(options "")(descr "")))\n',
    }
    for path, body in files.items():
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(body)

    print("Signals used:", ", ".join(f"{k}={v}" for k, v in names.items()))
    print("NSS pull-up:", "already on MCU sheet" if has_pullup else "added (R301)")
    rpt = os.path.join(PROJECT, "erc_lora.rpt")
    subprocess.run(["kicad-cli", "sch", "erc", "-o", rpt, sch], check=True)
    print(read(rpt))


if __name__ == "__main__":
    main()
