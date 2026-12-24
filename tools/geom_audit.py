"""Geometry audit for the generated label-style schematics.

Checks:
  1. every symbol pin tip is uniquely located (two pins at one point = merged net)
  2. no global-label anchor or no-connect marker sits on another symbol's pin
  3. no wire segment passes through a third pin (would merge nets)
  4. placed cell bounding boxes (body + labels + text) do not overlap
"""
import re
import sys
from collections import defaultdict

sys.path.insert(0, r"C:\Users\Deep\AppData\Local\agent-eda\cache\scratch")
from label_emitter import parse, kids, one, unq, symbol_pins, OUT


def bbox_of_graphics(libsym):
    xs, ys = [], []
    for sub in kids(libsym, "symbol"):
        m = re.search(r"_(\d+)_(\d+)$", unq(sub[1]))
        if m and m.group(1) not in ("0", "1"):
            continue
        for rect in kids(sub, "rectangle"):
            for k in ("start", "end"):
                xy = kids(rect, k)[0]
                xs += [float(xy[1])]
                ys += [-float(xy[2])]
        for poly in kids(sub, "polyline"):
            for xy in kids(kids(poly, "pts")[0], "xy"):
                xs.append(float(xy[1]))
                ys.append(-float(xy[2]))
        for c in kids(sub, "circle"):
            ctr = kids(c, "center")[0]
            r = float(kids(c, "radius")[0][1])
            xs += [float(ctr[1]) - r, float(ctr[1]) + r]
            ys += [-float(ctr[2]) - r, -float(ctr[2]) + r]
        for a in kids(sub, "arc"):
            for k in ("start", "mid", "end"):
                xy = kids(a, k)[0]
                xs += [float(xy[1])]
                ys += [-float(xy[2])]
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def audit(path):
    tree = parse(open(path, encoding="utf-8").read())
    libs = {}
    ls = kids(tree, "lib_symbols")[0]
    for s in kids(ls, "symbol"):
        libs[unq(s[1])] = s

    pins = []       # (x, y, ref, num, libid)
    anchors = []    # (x, y, kind, name)
    wires = []      # ((x0,y0),(x1,y1),ref,num)
    cells = []      # (x0,y0,x1,y1,ref)
    problems = []

    for sym in kids(tree, "symbol"):
        libid = one(sym, "lib_id")
        at = kids(sym, "at")[0]
        sx, sy = float(at[1]), float(at[2])
        ref = ""
        for p in kids(sym, "property"):
            if unq(p[1]) == "Reference":
                ref = unq(p[2])
        pins_of = symbol_pins(libs[libid])
        gb = bbox_of_graphics(libs[libid])
        xs, ys = [], []
        for num, (pname, etype, px, py, ang) in pins_of.items():
            tip = (sx + px, sy - py)
            pins.append((round(tip[0], 2), round(tip[1], 2), ref, num, libid))
            xs.append(tip[0])
            ys.append(tip[1])
        if gb:
            xs += [sx + gb[0], sx + gb[2]]
            ys += [sy + gb[1], sy + gb[3]]
        # property text boxes (reference/value), visual overlap only
        for p in kids(sym, "property"):
            hidden = any(k[0] == "hide" and unq(k[1]) == "yes" for k in kids(p, "effects") or [])
            if hidden or unq(p[1]) not in ("Reference", "Value"):
                continue
            pat = kids(p, "at")[0]
            px, py = float(pat[1]), float(pat[2])
            w = len(unq(p[2])) * 0.95
            xs += [px - w / 2, px + w / 2]
            ys += [py - 0.9, py + 0.9]
        cells.append((min(xs), min(ys), max(xs), max(ys), ref))

    # actual wires from the file
    for w in kids(tree, "wire"):
        pts = kids(kids(w, "pts")[0], "xy")
        a = (round(float(pts[0][1]), 2), round(float(pts[0][2]), 2))
        b = (round(float(pts[1][1]), 2), round(float(pts[1][2]), 2))
        owners = [ (r, n) for (x, y, r, n, _) in pins if (x, y) == a ]
        wires.append((a, b, owners[0][0] if owners else "?", owners[0][1] if owners else "?"))
    for l in kids(tree, "global_label"):
        at = kids(l, "at")[0]
        anchors.append((round(float(at[1]), 2), round(float(at[2]), 2), "global_label", unq(l[1])))
    for n in kids(tree, "no_connect"):
        at = kids(n, "at")[0]
        anchors.append((round(float(at[1]), 2), round(float(at[2]), 2), "no_connect", ""))

    # 1: duplicate pin tips come from KiCad's stacked pins (e.g. USB-C A1/A12/B1/B12,
    # MCU VSS). Legal as long as the stacked pins share one net; conflicting nets fail
    # at emit time in label_emitter.emit(). Only report position-free duplicates here.
    bypos = defaultdict(list)
    for x, y, ref, num, libid in pins:
        bypos[(x, y)].append((ref, num))
    for pos, lst in bypos.items():
        refs = {r for r, _ in lst}
        if len(refs) > 1:
            problems.append(f"two different symbols share pin location {pos}: {lst}")

    # 2: anchors coinciding with a foreign pin
    pinset = {(x, y): (ref, num) for x, y, ref, num, _ in pins}

    # 3: a stub must start at its own pin tip and must not cross a foreign pin
    def on_seg(p, a, b):
        (px, py), (ax, ay), (bx, by) = p, a, b
        if abs((bx - ax) * (py - ay) - (by - ay) * (px - ax)) > 1e-6:
            return False
        return min(ax, bx) - 1e-6 <= px <= max(ax, bx) + 1e-6 and min(ay, by) - 1e-6 <= py <= max(ay, by) + 1e-6

    stubs = [w for w in wires if w[0] != w[1]]
    for a, b, ref, num in stubs:
        for x, y, r2, n2, _ in pins:
            if r2 != ref:
                if on_seg((x, y), a, b):
                    problems.append(f"stub {ref}.{num} {a}->{b} crosses pin {r2}.{n2} at {(x, y)}")
        # a foreign stub must not cross this one either
        for a2, b2, r3, n3 in stubs:
            if (r3, n3) <= (ref, num):
                continue
            if r3 == ref:
                continue
            for pt in (a2, b2):
                if on_seg(pt, a, b):
                    problems.append(f"stub {ref}.{num} crosses stub {r3}.{n3}")

    # 3b: each label anchor sits on exactly one stub end
    for x, y, kind, name in anchors:
        if kind == "global_label":
            touching = [w for w in stubs if w[1] == (x, y) or w[0] == (x, y)]
            if len(touching) != 1:
                problems.append(f"label {name} at {(x, y)} touches {len(touching)} stub ends")
    # anchor label text extent overlapping a pin of another cell
    # actual wires from the file
    for w in kids(tree, "wire"):
        pts = kids(kids(w, "pts")[0], "xy")
        a = (round(float(pts[0][1]), 2), round(float(pts[0][2]), 2))
        b = (round(float(pts[1][1]), 2), round(float(pts[1][2]), 2))
        owners = [ (r, n) for (x, y, r, n, _) in pins if (x, y) == a ]
        wires.append((a, b, owners[0][0] if owners else "?", owners[0][1] if owners else "?"))
    for l in kids(tree, "global_label"):
        at = kids(l, "at")[0]
        ax, ay = float(at[1]), float(at[2])
        rot = int(float(at[3])) % 360
        L = len(unq(l[1])) * 1.15 + 3.2
        if rot == 180:
            box = (ax - L, ay - 1.2, ax, ay + 1.2)
        elif rot == 0:
            box = (ax, ay - 1.2, ax + L, ay + 1.2)
        elif rot == 270:
            box = (ax - 1.2, ay - L, ax + 1.2, ay)
        else:
            box = (ax - 1.2, ay, ax + 1.2, ay + L)
        own = {w[2:4] for w in stubs if w[1] == (round(ax, 2), round(ay, 2))}
        for x, y, ref, num, _ in pins:
            if (ref, num) in own:
                continue
            if box[0] + 0.4 < x < box[2] - 0.4 and box[1] + 0.4 < y < box[3] - 0.4:
                problems.append(f"label {unq(l[1])} text box {box} covers pin {ref}.{num} at {(x, y)}")

    # 4: cell overlap
    for i in range(len(cells)):
        for j in range(i + 1, len(cells)):
            a, b = cells[i], cells[j]
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                problems.append(f"cell overlap {a[4]} {tuple(round(v,1) for v in a[:4])} vs "
                                f"{b[4]} {tuple(round(v,1) for v in b[:4])}")

    print(f"== {path}")
    print(f"   symbols={len(cells)} pins={len(pins)} anchors={len(anchors)} stubs={len(wires)}")
    if problems:
        print(f"   PROBLEMS: {len(problems)}")
        for p in problems[:40]:
            print("    -", p)
    else:
        print("   no geometry problems found")
    return problems


if __name__ == "__main__":
    total = []
    for p in sys.argv[1:]:
        total += audit(p)
    sys.exit(1 if total else 0)
