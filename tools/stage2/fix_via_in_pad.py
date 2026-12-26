"""Move any via that overlaps a pad to a nearby free location, adding a short
same-net stub on F.Cu and B.Cu so existing connectivity is preserved."""
import sys, math, json
sys.path.insert(0, 'tools/stage2')
from helpers import *
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union

B = 'full/cansat.kicad_pcb'
b = load(B)
NM = 1_000_000

def pad_poly(p, layer):
    try:
        eps = p.GetEffectivePolygon(int(layer), 0)
        ring = eps.Outline(0)
        pts = [(ring.CPoint(i).x / NM, ring.CPoint(i).y / NM) for i in range(ring.PointCount())]
        if len(pts) >= 3:
            pg = Polygon(pts)
            return pg if pg.is_valid else pg.buffer(0)
    except Exception:
        pass
    bb = p.GetBoundingBox()
    return box(bb.GetX() / NM, bb.GetY() / NM, (bb.GetX() + bb.GetWidth()) / NM,
               (bb.GetY() + bb.GetHeight()) / NM)

pads = []        # (net, layer, polygon, ref, num)
allpad = []
holes = []       # (x,y,r)
for fp in b.GetFootprints():
    for p in fp.Pads():
        net = p.GetNetname()
        pos = p.GetPosition(); x = pos.x / NM; y = pos.y / NM
        drill = max(p.GetDrillSize().x, p.GetDrillSize().y) / NM
        if p.HasHole() and drill > 0:
            holes.append((x, y, drill / 2.0))
        for layer in (int(pcbnew.F_Cu), int(pcbnew.B_Cu)):
            if p.IsOnLayer(layer):
                pg = pad_poly(p, layer)
                pads.append((net, layer, pg, fp.GetReference(), p.GetNumber()))
                allpad.append(pg)
tracks = []
vias = []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        pos = t.GetPosition(); x = pos.x / NM; y = pos.y / NM
        r = t.GetWidth(pcbnew.F_Cu) / NM / 2.0
        holes.append((x, y, t.GetDrill() / NM / 2.0))
        vias.append((t, x, y, r, t.GetNetname()))
    else:
        s = t.GetStart(); e = t.GetEnd()
        tracks.append((t.GetNetname(), int(t.GetLayer()),
                       LineString([(s.x / NM, s.y / NM), (e.x / NM, e.y / NM)]).buffer(t.GetWidth() / NM / 2.0, cap_style='round')))
# keepouts (screw + footprint rule areas)
keepouts = []
for (cx, cy) in [(10.5, 10.5), (47.5, 10.5), (10.5, 47.5), (47.5, 47.5)]:
    keepouts.append(Point(cx, cy).buffer(2.6))
for fp in b.GetFootprints():
    try:
        fz = list(fp.Zones())
    except Exception:
        fz = []
    for z in fz:
        if not z.GetIsRuleArea():
            continue
        try:
            outlines = z.Outline()
            for oi in range(outlines.OutlineCount()):
                ring = outlines.Outline(oi)
                pts = [(ring.CPoint(i).x / NM, ring.CPoint(i).y / NM) for i in range(ring.PointCount())]
                if len(pts) >= 3:
                    pg = Polygon(pts)
                    keepouts.append(pg if pg.is_valid else pg.buffer(0))
        except Exception:
            pass
keep_u = unary_union(keepouts) if keepouts else None
edges = []
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        s = d.GetStart(); e = d.GetEnd()
        edges.append(LineString([(s.x / NM, s.y / NM), (e.x / NM, e.y / NM)]))
edge_u = unary_union(edges)
allpad_u = unary_union(allpad)

# net widths
WIDTH = {}
for n in ['BATT_P','BATT_N','CELL_P','BAT_MID','VBAT_SYS','SW_X','B5_OUT','+5V','VBUS']:
    WIDTH[n] = 1.0
WIDTH['+3V3'] = 0.5
def width_for(net):
    return WIDTH.get(net, 0.2)

def other_copper(net, layer):
    polys = []
    for pn, pl, pg, ref, num in pads:
        if pl == layer and pn != net:
            polys.append(pg)
    for tn, tl, pg in tracks:
        if tl == layer and tn != net:
            polys.append(pg)
    for t, x, y, r, vn in vias:
        if vn != net:
            polys.append(Point(x, y).buffer(r))
    return unary_union(polys) if polys else None

def find_spot(oldx, oldy, net, w, via_obj):
    layers = (int(pcbnew.F_Cu), int(pcbnew.B_Cu))
    other = {l: other_copper(net, l) for l in layers}
    clear = 0.2
    via_r = 0.3
    for rad in [0.55 + 0.1 * i for i in range(30)]:
        for ang in range(0, 360, 15):
            a = math.radians(ang)
            x = oldx + rad * math.cos(a)
            y = oldy + rad * math.sin(a)
            pt = Point(x, y)
            disc = pt.buffer(via_r)
            if allpad_u.distance(pt) < via_r + 0.02:
                continue
            if keep_u is not None and keep_u.distance(pt) < via_r + 0.05:
                continue
            if edge_u.distance(pt) < 0.5 + via_r + 0.05:
                continue
            ok = True
            for l in layers:
                if other[l] is not None and other[l].distance(disc) < clear + 0.02:
                    ok = False; break
            if not ok:
                continue
            for (hx, hy, hr) in holes:
                if math.hypot(hx - x, hy - y) < 0.15 + hr + 0.25 + 0.03:
                    ok = False; break
            if not ok:
                continue
            # connecting segments on both layers
            for l in layers:
                seg = LineString([(oldx, oldy), (x, y)]).buffer(w / 2.0, cap_style='round')
                if keep_u is not None and seg.distance(keep_u) < 0.01 and seg.intersects(keep_u):
                    ok = False; break
                if edge_u.distance(seg) < 0.5:
                    ok = False; break
                if other[l] is not None and other[l].distance(seg) < clear + 0.01:
                    ok = False; break
            if ok:
                return x, y
    return None

moved = []
for (v, x, y, r, net) in vias:
    pt = Point(x, y)
    if allpad_u.distance(pt) >= r - 1e-6:
        continue
    w = width_for(net)
    spot = None
    for tryw in [w, 0.6, 0.5, 0.4, 0.3]:
        spot = find_spot(x, y, net, tryw, v)
        if spot is not None:
            w = tryw
            break
    if spot is None:
        print("NO SPOT for", net, x, y)
        continue
    nx, ny = spot
    # add stubs on both layers before moving via
    for layer in (int(pcbnew.F_Cu), int(pcbnew.B_Cu)):
        add_track(b, net, layer, (round(x, 4), round(y, 4)), (round(nx, 4), round(ny, 4)), w)
    v.SetPosition(pcbnew.VECTOR2I(int(round(nx * NM)), int(round(ny * NM))))
    moved.append((net, round(x, 3), round(y, 3), round(nx, 3), round(ny, 3), w))
    print(f"moved via {net} ({x:.2f},{y:.2f}) -> ({nx:.2f},{ny:.2f}) w={w}")
print("moved", len(moved))
json.dump(moved, open('generated/pcb/via_moves.json', 'w'), indent=1)
save(b, B)
