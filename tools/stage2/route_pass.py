"""Run one LineExplore routing pass over a subset of nets on an already
partially routed board. Existing tracks/vias are passed as pre_items (kept
as obstacles for foreign nets); pads of target nets that are already
connected to another pad of the same net by existing copper are excluded
from the target list. All non-target pads become unique-named obstacles.
"""
import sys, os, json, math, time, subprocess

WS_TOOLS = r"C:/Users/Deep/AppData/Local/agent-eda/installs/969aa5154ee40f53/environments/40e6b0be67444cf89a0c2c99dc61e656/workspace/tools"
ENGINE = os.path.join(WS_TOOLS, "pcb_workflow", "router_tool", "engine")
sys.path.insert(0, WS_TOOLS)
sys.path.insert(0, ENGINE)
sys.path.insert(0, "tools/stage2")

import pcbnew
from board_geometry import extract_geometry

NM = 1_000_000

PWR_1A0 = ['BATT_P', 'BATT_N', 'CELL_P', 'BAT_MID', 'VBAT_SYS', 'SW_X', 'B5_OUT', '+5V', 'VBUS']
PWR_3V3 = ['+3V3']
RF = ['LORA_ANT_MOD', 'LORA_ANT']
ALL_POWER = PWR_1A0 + PWR_3V3


def drc_config(target_nets):
    classes = []
    if any(n in target_nets for n in PWR_1A0):
        classes.append({"name": "PWR_1A0", "nets": [n for n in PWR_1A0 if n in target_nets], "trace_width": 1.0})
    if any(n in target_nets for n in PWR_3V3):
        classes.append({"name": "PWR_3V3", "nets": [n for n in PWR_3V3 if n in target_nets], "trace_width": 0.5})
    if any(n in target_nets for n in RF):
        classes.append({"name": "RF_50R", "nets": [n for n in RF if n in target_nets], "trace_width": 1.7})
    return {
        "trace_width": 0.2, "clearance": 0.2, "via_drill": 0.3,
        "via_annular_ring": 0.15, "via_track_width": 0.6,
        "outline_clearance": 0.5, "hole_clearance": 0.25,
        "net_classes": classes,
    }


def connected_components(board, net):
    conn = board.GetConnectivity()
    groups = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for p in fp.Pads():
            if p.GetNetname() != net:
                continue
            pos = p.GetPosition()
            ident = (ref, round(pos.x / NM, 4), round(pos.y / NM, 4))
            try:
                items = conn.GetConnectedItems(p)
                key = tuple(sorted(int(i.this) for i in items))
            except Exception:
                key = ident
            groups.setdefault(key, []).append(ident)
    return list(groups.values())


def rect_poly(x1, y1, x2, y2):
    return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]


def circle_poly(cx, cy, r, n=32):
    return [[round(cx + r * math.cos(2 * math.pi * i / n), 4),
             round(cy + r * math.sin(2 * math.pi * i / n), 4)] for i in range(n)]


def existing_items(board):
    items = []
    for t in board.GetTracks():
        cls = t.GetClass()
        net = t.GetNetname()
        if cls == 'PCB_VIA':
            pos = t.GetPosition()
            items.append({"type": "via", "net": net,
                          "size": round(t.GetWidth(pcbnew.F_Cu) / NM, 4),
                          "drill": round(t.GetDrill() / NM, 4),
                          "p": [round(pos.x / NM, 4), round(pos.y / NM, 4)]})
        else:
            s = t.GetStart()
            e = t.GetEnd()
            items.append({"type": "track", "net": net, "layer": int(t.GetLayer()),
                          "width": round(t.GetWidth() / NM, 4),
                          "a": [round(s.x / NM, 4), round(s.y / NM, 4)],
                          "b": [round(e.x / NM, 4), round(e.y / NM, 4)]})
    return items


def main():
    board_in, board_out, nets_json, geo_out, routes_out, budget = sys.argv[1:7]
    target_nets = set(json.load(open(nets_json)))
    budget = float(budget)
    drc = drc_config(target_nets)

    board = pcbnew.LoadBoard(board_in)
    board.BuildConnectivity()
    board.GetConnectivity().RecalculateRatsnest()

    reps = {}
    skipped = {}
    for net in sorted(target_nets):
        comps = connected_components(board, net)
        if len(comps) <= 1:
            skipped[net] = len(comps)
            continue
        reps[net] = set()
        for comp in comps:
            reps[net].add(sorted(comp)[0])
    print("targets:", len(target_nets), "to route:", len(reps), "already connected:", skipped, flush=True)

    geo = extract_geometry(board_in, drc, verbose=False)
    pads = geo["pads"]
    fake_i = 0
    kept = 0
    for p in pads:
        net = p["net"]
        ident = (p.get("ref"), round(p["x"], 4), round(p["y"], 4))
        if net in reps and ident in reps[net]:
            kept += 1
            continue
        p["net"] = f"__blocked_{fake_i}"
        fake_i += 1
    print("kept representative pads:", kept, "blocked pads:", fake_i, flush=True)

    ko = []
    for (cx, cy) in [(10.5, 10.5), (47.5, 10.5), (10.5, 47.5), (47.5, 47.5)]:
        poly = circle_poly(cx, cy, 2.6)
        for layer in (int(pcbnew.F_Cu), int(pcbnew.B_Cu)):
            ko.append({"layer": layer, "net": None, "poly": poly, "holes": [], "ref": "screw_keepout"})
    for layer, poly in [
        (int(pcbnew.B_Cu), rect_poly(5.5, 20.0, 15.5, 27.5)),
        (int(pcbnew.F_Cu), rect_poly(6.2, 21.3, 12.5, 25.9)),
    ]:
        ko.append({"layer": layer, "net": None, "poly": poly, "holes": [], "ref": "crystal_keepout"})
    for layer, poly in [
        (int(pcbnew.B_Cu), rect_poly(43.5, 18.5, 58.0, 25.5)),
        (int(pcbnew.F_Cu), rect_poly(44.0, 20.8, 58.0, 23.4)),
    ]:
        ko.append({"layer": layer, "net": None, "poly": poly, "holes": [], "ref": "rf_keepout"})
    # footprint-local rule areas (J301, J401 keepouts): never route into them
    for fp in board.GetFootprints():
        try:
            fzones = list(fp.Zones())
        except Exception:
            fzones = []
        for z in fzones:
            if not z.GetIsRuleArea():
                continue
            try:
                outlines = z.Outline()
                for oi in range(outlines.OutlineCount()):
                    ring = outlines.Outline(oi)
                    poly = [[round(ring.CPoint(i).x / NM, 4), round(ring.CPoint(i).y / NM, 4)]
                            for i in range(ring.PointCount())]
                    if len(poly) >= 3:
                        for layer in z.GetLayerSet().Seq():
                            if int(layer) in (int(pcbnew.F_Cu), int(pcbnew.B_Cu)):
                                ko.append({"layer": int(layer), "net": None, "poly": poly,
                                           "holes": [], "ref": "fp_keepout_" + fp.GetReference()})
            except Exception:
                pass
    geo["copper_graphics"] = list(geo.get("copper_graphics") or []) + ko

    pre = existing_items(board)
    geo["pre_items"] = pre
    with open(geo_out, "w") as f:
        json.dump(geo, f)
    print("geo written:", geo_out, "pre_items:", len(pre), flush=True)

    deadline = time.monotonic() + budget
    engine = os.environ.get("LE_ENGINE", ENGINE)
    cmd = [sys.executable, "-u", os.path.join(engine, "lineexplore.py"),
           "--geometry-stage", os.path.abspath(geo_out), os.path.abspath(routes_out),
           "2.0", str(deadline)]
    print("running geometry stage...", engine, flush=True)
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=engine, capture_output=True, text=True)
    print("geometry stage exit", proc.returncode, "elapsed", round(time.time() - t0, 1), flush=True)
    if proc.stdout.strip():
        print("---- engine stdout (tail) ----")
        print("\n".join(proc.stdout.strip().splitlines()[-40:]), flush=True)
    if proc.stderr.strip():
        print("---- engine stderr ----")
        print(proc.stderr[-3000:], flush=True)
    if not os.path.exists(routes_out):
        print("NO ROUTES FILE")
        sys.exit(1)
    routes = json.load(open(routes_out))
    items = routes.get("items", [])
    pre_keys = {json.dumps(it, sort_keys=True) for it in pre}
    new_items = [it for it in items if json.dumps(it, sort_keys=True) not in pre_keys]
    print("items total", len(items), "new", len(new_items), "failures", len(routes.get("failures", {})), flush=True)

    b2 = pcbnew.LoadBoard(board_in)
    nt = nv = 0
    for it in new_items:
        net = b2.FindNet(it["net"])
        if it["type"] == "track":
            t = pcbnew.PCB_TRACK(b2)
            t.SetStart(pcbnew.VECTOR2I(int(round(it["a"][0] * NM)), int(round(it["a"][1] * NM))))
            t.SetEnd(pcbnew.VECTOR2I(int(round(it["b"][0] * NM)), int(round(it["b"][1] * NM))))
            t.SetLayer(int(it["layer"]))
            t.SetWidth(int(round(float(it["width"]) * NM)))
            if net is not None:
                t.SetNet(net)
            b2.Add(t)
            nt += 1
        elif it["type"] == "via":
            v = pcbnew.PCB_VIA(b2)
            v.SetPosition(pcbnew.VECTOR2I(int(round(it["p"][0] * NM)), int(round(it["p"][1] * NM))))
            v.SetWidth(int(round(float(it.get("size", 0.6)) * NM)))
            v.SetDrill(int(round(float(it.get("drill", 0.3)) * NM)))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            try:
                v.SetLayerSet(pcbnew.LSET.AllCuMask())
            except Exception:
                pass
            if net is not None:
                v.SetNet(net)
            b2.Add(v)
            nv += 1
    pcbnew.SaveBoard(board_out, b2)
    print("applied", nt, "tracks", nv, "vias ->", board_out, flush=True)
    fails = routes.get("failures", {})
    for n, f in sorted(fails.items()):
        print("  FAIL", n, f, flush=True)


if __name__ == "__main__":
    main()
