"""Move vias that overlap pad copper to a nearby free spot, connecting the old
and new via position with a short same-net stub (straight or L-shaped) on
F.Cu and B.Cu so existing connectivity is preserved.  Avoids other-net copper
by 0.2 mm, pad copper (any net), keepouts, board edge and hole-to-hole."""
import sys, math, json, collections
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

pads = []          # (net, layer, poly)
allpad = []
holes = []         # (x, y, r)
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
allpad_u = unary_union(allpad)
tracks = []
vias = []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        pos = t.GetPosition(); x = pos.x / NM; y = pos.y / NM
        r = t.GetWidth(pcbnew.F_Cu) / NM / 2.0
        holes.append((x, y, t.GetDrill() / NM / 2.0))
        vias.append([t, x, y, r, t.GetNetname()])
    else:
        s = t.GetStart(); e = t.GetEnd()
        tracks.append((t.GetNetname(), int(t.GetLayer()),
                       LineString([(s.x / NM, s.y / NM), (e.x / NM, e.y / NM)]).buffer(
                           t.GetWidth() / NM / 2.0, cap_style='round')))
keepouts = [Point(cx, cy).buffer(2.6) for (cx, cy) in [(10.5, 10.5), (47.5, 10.5), (10.5, 47.5), (47.5, 47.5)]]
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
keep_u = unary_union(keepouts)
edges = []
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        s = d.GetStart(); e = d.GetEnd()
        edges.append(LineString([(s.x / NM, s.y / NM), (e.x / NM, e.y / NM)]))
edge_u = unary_union(edges)
WIDTH = {}
for n in ['BATT_P','BATT_N','CELL_P','BAT_MID','VBAT_SYS','SW_X','B5_OUT','+5V','VBUS']:
    WIDTH[n] = 1.0
WIDTH['+3V3'] = 0.5
W = lambda n: WIDTH.get(n, 0.2)
clear = 0.2
via_r = 0.3
layers = (int(pcbnew.F_Cu), int(pcbnew.B_Cu))

def other_copper(net, layer):
    polys = [pg for pn, pl, pg in pads if pl == layer and pn != net]
    polys += [pg for tn, tl, pg in tracks if tl == layer and tn != net]
    polys += [Point(x, y).buffer(r) for t, x, y, r, vn in vias if vn != net]
    return unary_union(polys) if polys else None

def via_free(x, y, other, new_vias):
    pt = Point(x, y)
    disc = pt.buffer(via_r)
    if allpad_u.distance(pt) < via_r + 0.03:
        return False
    if keep_u.distance(disc) < 0.05:
        return False
    if edge_u.distance(pt) < 0.5 + via_r + 0.05:
        return False
    for (hx, hy, hr) in holes:
        if math.hypot(hx - x, hy - y) < 0.15 + hr + 0.25 + 0.03:
            return False
    for (nx, ny) in new_vias:
        if math.hypot(nx - x, ny - y) < 0.6:
            return False
    for l in layers:
        if other[l] is not None and other[l].distance(disc) < clear + 0.02:
            return False
    return True

def stub_free(pts, w, other):
    for l in layers:
        for a, c in zip(pts[:-1], pts[1:]):
            seg = LineString([a, c]).buffer(w / 2.0, cap_style='round')
            if keep_u.distance(seg) < 0.02:
                return False
            if edge_u.distance(seg) < 0.5:
                return False
            if other[l] is not None and other[l].distance(seg) < clear + 0.02:
                return False
    return True

moved = []
new_vias = []
for entry in vias:
    t, ox, oy, r, net = entry
    if allpad_u.distance(Point(ox, oy)) >= r - 1e-6:
        continue
    other = {l: other_copper(net, l) for l in layers}
    w = W(net)
    best = None
    rad = 0.5
    while rad <= 8.0 and best is None:
        for ang in range(0, 360, 5):
            a = math.radians(ang)
            nx = ox + rad * math.cos(a); ny = oy + rad * math.sin(a)
            if not via_free(nx, ny, other, new_vias):
                continue
            for pts in ([(ox, oy), (nx, ny)], [(ox, oy), (nx, oy), (nx, ny)], [(ox, oy), (ox, ny), (nx, ny)]):
                if stub_free(pts, w, other):
                    best = (nx, ny, pts)
                    break
            if best:
                break
        rad += 0.1
    if not best:
        print("NO SPOT for", net, round(ox, 2), round(oy, 2))
        continue
    nx, ny, pts = best
    for a, c in zip(pts[:-1], pts[1:]):
        for layer in layers:
            add_track(b, net, layer, (round(a[0], 4), round(a[1], 4)), (round(c[0], 4), round(c[1], 4)), w)
    t.SetPosition(pcbnew.VECTOR2I(int(round(nx * NM)), int(round(ny * NM))))
    new_vias.append((nx, ny))
    moved.append((net, round(ox, 3), round(oy, 3), round(nx, 3), round(ny, 3), w))
    print(f"moved via {net} ({ox:.2f},{oy:.2f}) -> ({nx:.2f},{ny:.2f}) w={w}")
print("moved", len(moved))
json.dump(moved, open('generated/pcb/via_moves4.json', 'w'), indent=1)
save(b, B)
