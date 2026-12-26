"""Move any via that overlaps pad copper to a nearby free spot, adding a
short same-net stub on F.Cu and B.Cu so existing connectivity is preserved."""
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

pads = []
allpad = []
holes = []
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
                pads.append((net, layer, pg))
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
                       LineString([(s.x / NM, s.y / NM), (e.x / NM, e.y / NM)]).buffer(
                           t.GetWidth() / NM / 2.0, cap_style='round')))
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

WIDTH = {}
for n in ['BATT_P','BATT_N','CELL_P','BAT_MID','VBAT_SYS','SW_X','B5_OUT','+5V','VBUS']:
    WIDTH[n] = 1.0
WIDTH['+3V3'] = 0.5
def width_for(net):
    return WIDTH.get(net, 0.2)

def other_copper(net, layer):
    polys = []
    for pn, pl, pg in pads:
        if pl == layer and pn != net:
            polys.append(pg)
    for tn, tl, pg in tracks:
        if tl == layer and tn != net:
            polys.append(pg)
    for t, x, y, r, vn in vias:
        if vn != net:
            polys.append(Point(x, y).buffer(r))
    return unary_union(polys) if polys else None

layers = (int(pcbnew.F_Cu), int(pcbnew.B_Cu))
other = {l: other_copper(None, l) for l in layers}   # rebuilt per net below
clear = 0.2
via_r = 0.3

def spot_ok(x, y, net, w):
    pt = Point(x, y)
    disc = pt.buffer(via_r)
    # no via copper on any pad (any net)
    if allpad_u.distance(pt) < via_r + 0.03:
        return False
    if keep_u is not None and keep_u.distance(pt) < via_r + 0.05:
        return False
    if edge_u.distance(pt) < 0.5 + via_r + 0.05:
        return False
    for (hx, hy, hr) in holes:
        if math.hypot(hx - x, hy - y) < 0.15 + hr + 0.25 + 0.03:
            return False
    for l in layers:
        if other[l] is not None and other[l].distance(disc) < clear + 0.02:
            return False
        seg = LineString([(ox, oy), (x, y)]).buffer(w / 2.0, cap_style='round')
        if keep_u is not None and seg.intersects(keep_u):
            return False
        if edge_u.distance(seg) < 0.5:
            return False
        if other[l] is not None and other[l].distance(seg) < clear + 0.02:
            return False
    return True

moved = []
for (v, ox, oy, r, net) in vias:
    disc0 = Point(ox, oy).buffer(r)
    if allpad_u.distance(Point(ox, oy)) >= r - 1e-6:
        continue
    other = {l: other_copper(net, l) for l in layers}
    w = width_for(net)
    found = None
    for tryw in [w, 0.6, 0.5, 0.4, 0.3, 0.25, 0.2]:
        for rad in [0.5 + 0.1 * i for i in range(45)]:
            for ang in range(0, 360, 10):
                a = math.radians(ang)
                x = ox + rad * math.cos(a)
                y = oy + rad * math.sin(a)
                if spot_ok(x, y, net, tryw):
                    found = (x, y, tryw)
                    break
            if found:
                break
        if found:
            break
    if not found:
        print("NO SPOT for", net, ox, oy)
        continue
    nx, ny, w = found
    for layer in layers:
        add_track(b, net, layer, (round(ox, 4), round(oy, 4)), (round(nx, 4), round(ny, 4)), w)
    v.SetPosition(pcbnew.VECTOR2I(int(round(nx * NM)), int(round(ny * NM))))
    moved.append((net, round(ox, 3), round(oy, 3), round(nx, 3), round(ny, 3), w))
    print(f"moved via {net} ({ox:.2f},{oy:.2f}) -> ({nx:.2f},{ny:.2f}) w={w}")
print("moved", len(moved))
json.dump(moved, open('generated/pcb/via_moves2.json', 'w'), indent=1)
save(b, B)
