"""CanSat label-style schematic emitter.

Takes the circuit_synth JSON netlist (canonical connectivity) and an existing
schematic for the flattened lib_symbols definitions, and emits a KiCad
schematic where every connected pin has a short stub wire ending in a global
net label. Unused pins get explicit no-connect markers unless the symbol pin
is already of type no_connect. Nothing about parts, values, footprints or
pin-to-net assignment is changed.
"""
import json
import re
import uuid

STUB = 2.54            # stub wire length from pin tip to label anchor (mm)
PAD = 8.89             # spacing between packed symbol cells (mm)
MARGIN = 12.7          # page margin (mm)

# ----------------------------------------------------------------------------
# minimal s-expression helpers
# ----------------------------------------------------------------------------
def parse(text):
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
    return s[1:-1] if isinstance(s, str) and s.startswith('"') else s


def kids(node, key):
    return [n for n in node if isinstance(n, list) and n and n[0] == key]


def one(node, key):
    f = kids(node, key)
    return unq(f[0][1]) if f else ""


def walk(node, key):
    for n in node:
        if isinstance(n, list):
            if n and n[0] == key:
                yield n
            yield from walk(n, key)


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def load_lib_symbols(sch_path):
    """Read lib_symbols from a full .kicad_sch or a standalone (lib_symbols ...) file."""
    tree = parse(open(sch_path, encoding="utf-8").read())
    if isinstance(tree, list) and tree and tree[0] == "lib_symbols":
        ls = [tree]
    else:
        ls = kids(tree, "lib_symbols")
    if not ls:
        raise RuntimeError("no lib_symbols in " + sch_path)
    out = {}
    for s in kids(ls[0], "symbol"):
        out[unq(s[1])] = s
    return out


def symbol_pins(libsym):
    """{number: (name, etype, x, y, angle)} for unit 0/1 sub-symbols."""
    pins = {}
    for sub in kids(libsym, "symbol"):
        m = re.search(r"_(\d+)_(\d+)$", unq(sub[1]))
        if m and m.group(1) not in ("0", "1"):
            continue
        for p in kids(sub, "pin"):
            etype = p[1]
            num = one(p, "number")
            at = kids(p, "at")[0]
            pins[num] = (one(p, "name"), etype, float(at[1]), float(at[2]),
                         float(at[3]) if len(at) > 3 else 0.0)
    return pins


# outward direction (schematic coords, +y down) indexed by pin angle (pin angle
# points from the pin tip into the symbol body)
OUT = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}


def label_len(name):
    return len(name) * 1.15 + 3.2


def pin_geometry(pins, nets):
    """Per-pin render info: num -> dict(net, tip, end, rot, just, bbox).

    Labels are kept horizontal (KiCad rot 0 = text to the right of the anchor,
    rot 180 = text to the left) so text never runs along the symbol body axis.
    Left-side pins get rot 180, everything else rot 0.
    """
    out = {}
    for num, (pname, etype, px, py, ang) in pins.items():
        tip = (px, -py)
        ang_i = int(round(ang)) % 360
        ox, oy = OUT[ang_i]
        end = (round(tip[0] + ox * STUB, 2), round(tip[1] + oy * STUB, 2))
        net = nets.get(num)
        if net:
            L = label_len(net)
            rot, just = (180, "right") if ox < 0 else (0, "left")
            if rot == 180:
                box = (end[0] - L, end[1] - 1.2, end[0], end[1] + 1.2)
            else:
                box = (end[0], end[1] - 1.2, end[0] + L, end[1] + 1.2)
            out[num] = dict(net=net, tip=tip, end=end, rot=rot, just=just, bbox=box, etype=etype)
        else:
            out[num] = dict(net=None, tip=tip, end=None, rot=None, just=None,
                            bbox=(tip[0] - 0.6, tip[1] - 0.6, tip[0] + 0.6, tip[1] + 0.6),
                            etype=etype)
    return out


def emit(json_path, sch_path, out_path, title):
    data = json.load(open(json_path, encoding="utf-8"))
    libs = load_lib_symbols(sch_path)
    comps = data["components"]
    nets = data["nets"]

    pin2net = {}
    for nname, nd in nets.items():
        for node in nd["nodes"]:
            key = (node["component"], str(node["pin"]["number"]))
            if key in pin2net and pin2net[key] != nname:
                raise RuntimeError(f"pin {key} on two nets: {pin2net[key]} / {nname}")
            pin2net[key] = nname

    # ---- build cells -------------------------------------------------------
    cells = []
    for ref, c in comps.items():
        libid = c["symbol"]
        if libid not in libs:
            raise RuntimeError(f"symbol {libid} for {ref} not in lib_symbols of {sch_path}")
        pins = symbol_pins(libs[libid])
        pnets = {num: pin2net.get((ref, num)) for num in pins}
        # all pins of this component must exist in the symbol
        unknown = [k for k in pin2net if k[0] == ref and k[1] not in pins]
        if unknown:
            raise RuntimeError(f"{ref}: netlist pins not in symbol: {unknown}")
        geo = pin_geometry(pins, pnets)
        # inner bbox from pins/labels
        xs0 = [g["bbox"][0] for g in geo.values()]
        ys0 = [g["bbox"][1] for g in geo.values()]
        xs1 = [g["bbox"][2] for g in geo.values()]
        ys1 = [g["bbox"][3] for g in geo.values()]
        bx0, by0, bx1, by1 = min(xs0), min(ys0), max(xs1), max(ys1)
        # reference / value text placement
        is_flag = ref.startswith("#")
        pin_x = sorted({round(p[2], 3) for p in pins.values()})
        vertical_2pin = len(pins) <= 2 and len(pin_x) == 1 and all(
            int(round(p[4])) % 360 in (90, 270) for p in pins.values())
        props = []
        if is_flag:
            ref_pos = (0.0, by0 - 2.0)
            val_pos = (0.0, by1 + 2.6)
            hide_ref = True
        elif vertical_2pin:
            ref_pos = (2.6, -1.6)
            val_pos = (2.6, 1.6)
            hide_ref = False
            bx1 = max(bx1, 2.6 + len(c["value"]) * 0.95 + 1.0)
        else:
            ref_pos = (0.0, by0 - 2.6)
            val_pos = (0.0, by1 + 2.6)
            hide_ref = False
        # include text in final bbox
        bx0 = min(bx0, ref_pos[0] - (len(ref) * 0.9 if not hide_ref else 0) / 2)
        bx1 = max(bx1, ref_pos[0] + (len(ref) * 0.9 if not hide_ref else 0) / 2)
        bx0 = min(bx0, val_pos[0] - len(c["value"]) * 0.9 / 2)
        bx1 = max(bx1, val_pos[0] + len(c["value"]) * 0.9 / 2)
        by0 = min(by0, ref_pos[1] - 1.6)
        by1 = max(by1, val_pos[1] + 1.6)
        cells.append(dict(ref=ref, comp=c, libid=libid, geo=geo, pins=pins,
                          bbox=(bx0, by0, bx1, by1), props=(ref_pos, val_pos, hide_ref),
                          flag=is_flag))

    # ---- shelf packing into pages -----------------------------------------
    def pack(page_w, page_h):
        usable_w = page_w - 2 * MARGIN
        usable_h = page_h - 2 * MARGIN
        x = 0.0
        y = 0.0
        row_h = 0.0
        placed = []
        for cell in cells:
            bx0, by0, bx1, by1 = cell["bbox"]
            cw, ch = bx1 - bx0, by1 - by0
            if x > 0 and x + cw > usable_w:
                x = 0.0
                y += row_h + PAD
                row_h = 0.0
            # symbol centre within cell such that bbox min lands at (x,y)
            sx = MARGIN + x - bx0
            sy = MARGIN + y - by0
            # snap to 1.27 grid
            sx = round(sx / 1.27) * 1.27
            sy = round(sy / 1.27) * 1.27
            placed.append((cell, sx, sy))
            x += cw + PAD
            row_h = max(row_h, ch)
        total_h = y + row_h + 2 * MARGIN
        ok = total_h <= page_h and all(
            sx + cell["bbox"][2] <= page_w - MARGIN + 1e-6 and
            sy + cell["bbox"][3] <= page_h - MARGIN + 1e-6 for cell, sx, sy in placed)
        return ok, placed

    paper = None
    for name, (w, h) in (("A4", (297, 210)), ("A3", (420, 297)),
                         ("A2", (594, 420)), ("A1", (841, 594)), ("A0", (1189, 841))):
        ok, placed = pack(w, h)
        if ok:
            paper = (name, w, h)
            break
    if paper is None:
        raise RuntimeError("content does not fit a standard page")

    # ---- emit --------------------------------------------------------------
    items = []
    root_uuid = str(uuid.uuid4())
    nc_count = 0
    nl_count = 0
    nw_count = 0
    for cell, sx, sy in placed:
        c = cell["comp"]
        ref = cell["ref"]
        (rx, ry), (vx, vy), hide_ref = cell["props"]
        lib_id = cell["libid"]
        def prop(key, val, px, py, hide=False):
            h = " (hide yes)" if hide else ""
            return (f'(property {q(key)} {q(val)} (at {sx + px:.2f} {sy + py:.2f} 0)'
                    f' (effects (font (size 1.27 1.27)){h}))')
        body = [
            f'(symbol (lib_id {q(lib_id)}) (at {sx:.2f} {sy:.2f} 0) (unit 1)'
            f' (exclude_from_sim no) (in_bom {"no" if cell["flag"] else "yes"}) (on_board yes)'
            f' (dnp no) (uuid "{uuid.uuid4()}")',
            '  ' + prop("Reference", ref, rx, ry, hide_ref),
            '  ' + prop("Value", c["value"], vx, vy),
            '  ' + prop("Footprint", c.get("footprint", ""), 0.0, 0.0, True),
            '  ' + prop("Datasheet", c.get("datasheet", ""), 0.0, 0.0, True),
            f'  (instances (project "schematic" (path "/{root_uuid}" (reference {q(ref)}) (unit 1))))',
            ')',
        ]
        items.append("\n".join(body))
        seen = {}
        for num, (pname, etype, px, py, ang) in cell["pins"].items():
            g = cell["geo"][num]
            tipx, tipy = round(sx + g["tip"][0], 2), round(sy + g["tip"][1], 2)
            if g["net"]:
                ex, ey = round(sx + g["end"][0], 2), round(sy + g["end"][1], 2)
                key = (tipx, tipy, g["net"])
                if key in seen:
                    continue          # stacked pin, same net: one stub/label is enough
                clash = [k for k in seen if k[0] == tipx and k[1] == tipy and k[2] != g["net"]]
                if clash:
                    raise RuntimeError(
                        f"{ref}: stacked pins at {(tipx, tipy)} on different nets "
                        f"({seen[clash[0]]} / {g['net']}) - resolve in the source circuit")
                seen[key] = f"{ref}.{num}"
                items.append(
                    f'(wire (pts (xy {tipx:.2f} {tipy:.2f}) (xy {ex:.2f} {ey:.2f}))'
                    f' (stroke (width 0) (type default)) (uuid "{uuid.uuid4()}"))')
                nw_count += 1
                items.append(
                    f'(global_label {q(g["net"])} (shape passive) (at {ex:.2f} {ey:.2f} {g["rot"]})'
                    f' (effects (font (size 1.27 1.27)) (justify {g["just"]})) (uuid "{uuid.uuid4()}"))')
                nl_count += 1
            else:
                if etype == "no_connect":
                    continue
                if (tipx, tipy) in seen:
                    continue
                seen[(tipx, tipy)] = f"{ref}.{num}"
                items.append(f'(no_connect (at {tipx:.2f} {tipy:.2f}) (uuid "{uuid.uuid4()}"))')
                nc_count += 1

    lib_block = "\n".join(dump(libs[name]) for name in sorted(libs))
    text = (
        f'(kicad_sch (version 20250114) (generator "cansat_gen") (generator_version "9.0")\n'
        f'(uuid "{root_uuid}") (paper "{paper[0]}")\n'
        f'(title_block (title {q(title)}))\n'
        f'(lib_symbols\n{lib_block}\n)\n' + "\n".join(items) +
        '\n(sheet_instances (path "/" (page "1"))))\n')
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return dict(paper=paper[0], placed=len(placed), labels=nl_count, stubs=nw_count,
                no_connects=nc_count)
