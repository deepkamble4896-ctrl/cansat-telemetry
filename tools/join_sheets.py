#!/usr/bin/env python3
"""Joins the five CanSat sheets into one KiCad project (full/cansat.kicad_sch) and runs ERC.

Adapted from the earlier Desktop join_sheets trick:
  * shared net labels become global labels (already global in the regenerated sheets)
  * temporary PWR_FLAGs used for single-sheet ERC are dropped from lora/storage/sensors
    together with the +3V3/GND labels that only sat on their pins
  * on the MCU sheet a flag is kept when its rail is NOT supplied by the power sheet
    (this keeps the PWR_FLAG on VDDA), and dropped otherwise
  * the source sheet files are not changed
"""
import os
import re
import subprocess
import sys
import tempfile
import uuid

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEETS = ["power", "mcu", "lora", "storage", "sensors"]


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


def q(text):
    return '"' + text + '"'


def labels(tree):
    names = {unq(n[1]) for key in ("label", "global_label") for n in kids(tree, key)}
    for sym in kids(tree, "symbol"):
        if one(sym, "lib_id").startswith("power:") and "PWR_FLAG" not in one(sym, "lib_id"):
            names |= {unq(p[2]) for p in kids(sym, "property") if unq(p[1]) == "Value"}
    return names


def is_flag(sym):
    return "PWR_FLAG" in one(sym, "lib_id")


def reference(sym):
    return next(unq(p[2]) for p in kids(sym, "property") if unq(p[1]) == "Reference")


def spot(node):
    at = kids(node, "at")[0]
    return round(float(at[1]), 2), round(float(at[2]), 2)


def removals(sheet, tree, supplied):
    """Temporary flags to take out, together with labels that only sat on their pins."""
    if sheet == "power":
        return []
    symbols = kids(tree, "symbol")
    flags = [s for s in symbols if is_flag(s)]
    if sheet != "mcu":
        where = {spot(f) for f in flags}
        return flags + [n for n in kids(tree, "global_label") if spot(n) in where]
    # MCU: keep a flag when its net is not already supplied by the power sheet
    # (VDDA is fed through FB1 and needs its own PWR_FLAG; +3V3/GND/+5V do not).
    # The emitter gives each flag a short stub + global label, so a dropped flag
    # takes its stub wire and label with it or the label/wire would dangle.
    wires = []
    for w in kids(tree, "wire"):
        pts = kids(kids(w, "pts")[0], "xy")
        a = (round(float(pts[0][1]), 2), round(float(pts[0][2]), 2))
        b = (round(float(pts[1][1]), 2), round(float(pts[1][2]), 2))
        wires.append((w, a, b))
    drop = []
    for f in flags:
        s = spot(f)
        stub = next(((w, a, b) for w, a, b in wires if a == s or b == s), None)
        if stub is None:
            continue                      # no stub: leave the flag untouched
        other = stub[2] if stub[1] == s else stub[1]
        label = next((n for n in kids(tree, "global_label") if spot(n) == other), None)
        if label is not None and unq(label[1]) in supplied:
            drop += [f, stub[0], label]
    return drop


def rename_power(tree):
    """Give the power sheet's battery-sense and boost-enable nets the MCU's names."""
    nodes = kids(tree, "label") + kids(tree, "global_label")
    names = {unq(n[1]) for n in nodes}
    for wanted, pattern in (("VBAT_ADC", r"BAT.*(ADC|SENSE|SNS|MON|DIV)"),
                            ("5V_EN", r"(5V|BOOST).*EN|EN.*(5V|BOOST)")):
        hits = [n for n in names if re.search(pattern, n.upper())]
        if wanted in names:
            continue
        if len(hits) != 1:
            print(f"NO MATCH for {wanted}: {hits}")
            continue
        for node in nodes:
            if unq(node[1]) == hits[0]:
                node[1] = q(wanted)
        print(f"Renamed {hits[0]} -> {wanted}")
    print("Power sheet names:", ", ".join(sorted(labels(tree))))


def join(trees):
    rename_power(trees["power"])
    supplied = labels(trees["power"])
    count = {}
    for tree in trees.values():
        for name in labels(tree):
            count[name] = count.get(name, 0) + 1
    shared = {n for n, c in count.items() if c > 1}

    root_id, used, files, boxes = str(uuid.uuid4()), set(), {}, []
    for index, (sheet, tree) in enumerate(trees.items()):
        box_id = str(uuid.uuid4())
        out = [tree[0]]
        gone = [id(n) for n in removals(sheet, tree, supplied)]
        for node in tree[1:]:
            key = node[0] if isinstance(node, list) else None
            if key == "sheet_instances" or id(node) in gone:
                continue
            if key == "label" and unq(node[1]) in shared:
                node = ["global_label", node[1], ["shape", "passive"]] + node[2:]
            if key == "symbol":
                old = reference(node)
                new = old
                stem = re.sub(r"\d+$", "", old)
                number = 1
                while new in used:
                    new = f"{stem}{(index + 1) * 100 + number}"
                    number += 1
                used.add(new)
                unit = one(node, "unit") or "1"
                for p in kids(node, "property"):
                    if unq(p[1]) == "Reference":
                        p[2] = q(new)
                node = [n for n in node if not (isinstance(n, list) and n[0] == "instances")]
                node.append(["instances", ["project", q("cansat"),
                             ["path", q(f"/{root_id}/{box_id}"), ["reference", q(new)], ["unit", unit]]]])
            out.append(node)
        files[sheet + ".kicad_sch"] = "(" + "\n".join(dump(n) for n in out) + ")\n"

        x, y = 25.4 + 63.5 * (index % 3), 38.1 + 50.8 * (index // 3)
        font = "(effects (font (size 1.27 1.27)) (justify left))"
        boxes.append(
            f'(sheet (at {x:.2f} {y:.2f}) (size 50.8 25.4) (stroke (width 0.1524) (type solid))'
            f' (fill (color 0 0 0 0.0000)) (uuid "{box_id}")'
            f' (property "Sheetname" "{sheet.capitalize()}" (at {x:.2f} {y - 1.27:.2f} 0) {font})'
            f' (property "Sheetfile" "{sheet}.kicad_sch" (at {x:.2f} {y + 27.94:.2f} 0) {font})'
            f' (instances (project "cansat" (path "/{root_id}" (page "{index + 2}")))))')
    root = ('(kicad_sch (version 20250114) (generator "cansat_gen") (generator_version "9.0")\n'
            f'(uuid "{root_id}") (paper "A4")\n(title_block (title "CanSat Telemetry Board"))\n(lib_symbols)\n'
            + "\n".join(boxes) + '\n(sheet_instances (path "/" (page "1"))))\n')
    return root, files, shared


def main():
    trees = {}
    for sheet in SHEETS:
        path = os.path.join(PROJECT, "generated", sheet, "schematic", "schematic.kicad_sch")
        if not os.path.exists(path):
            sys.exit("STOP: missing " + path)
        with open(path, encoding="utf-8") as f:
            trees[sheet] = parse(f.read())
    root, files, shared = join(trees)

    out = os.path.join(PROJECT, "full")
    os.makedirs(out, exist_ok=True)
    lib = PROJECT.replace("\\", "/") + "/lib/"
    files["cansat.kicad_sch"] = root
    files["cansat.kicad_pro"] = "{}\n"
    files["sym-lib-table"] = f'(sym_lib_table (version 7) (lib (name "CanSat")(type "KiCad")(uri "{lib}CanSat.kicad_sym")(options "")(descr "")))\n'
    files["fp-lib-table"] = f'(fp_lib_table (version 7) (lib (name "CanSat")(type "KiCad")(uri "{lib}CanSat.pretty")(options "")(descr "")))\n'
    for name, text in files.items():
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    sch = os.path.join(out, "cansat.kicad_sch")
    rpt = os.path.join(PROJECT, "erc_full.rpt")
    subprocess.run(["kicad-cli", "sch", "erc", "-o", rpt, sch], check=True)
    print(read(rpt))
    print("Names shared between sheets:", ", ".join(sorted(shared)))


if __name__ == "__main__":
    main()
