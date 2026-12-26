"""Add GND stitching vias 0.6/0.3 on a grid, avoiding copper, pads, holes,
board edge and keepouts.  Run after the GND zones are added; then refill.
"""
import sys, math, json
sys.path.insert(0, 'tools/stage2')
from helpers import *
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union

B = 'full/cansat.kicad_pcb'
b = load(B)
NM = 1_000_000

def poly_from_pad(p, layer):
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

# obstacles: foreign-net copper on F and B, all pads (for via-in-pad), holes
foreign = {int(pcbnew.F_Cu): [], int(pcbnew.B_Cu): []}
allpad = []
holes = []   # (x, y, r_hole)
for fp in b.GetFootprints():
    for p in fp.Pads():
        net = p.GetNetname()
        pos = p.GetPosition(); x = pos.x / NM; y = pos.y / NM
        through = p.HasHole()
        drill = max(p.GetDrillSize().x, p.GetDrillSize().y) / NM
        if through and drill > 0:
            holes.append((x, y, drill / 2.0))
        for layer in (int(pcbnew.F_Cu), int(pcbnew.B_Cu)):
            if p.IsOnLayer(layer):
                pg = poly_from_pad(p, layer)
                allpad.append(pg)
                if net != 'GND':
                    foreign[layer].append(pg)
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        pos = t.GetPosition(); x = pos.x / NM; y = pos.y / NM
        r = t.GetWidth(pcbnew.F_Cu) / NM / 2.0
        d = t.GetDrill() / NM / 2.0
        holes.append((x, y, d))
        disc = Point(x, y).buffer(r)
        for layer in (int(pcbnew.F_Cu), int(pcbnew.B_Cu)):
            if t.GetNetname() != 'GND':
                foreign[layer].append(disc)
            allpad.append(disc)
    else:
        s = t.GetStart(); e = t.GetEnd()
        if t.GetNetname() == 'GND':
            continue
        seg = LineString([(s.x / NM, s.y / NM), (e.x / NM, e.y / NM)]).buffer(t.GetWidth() / NM / 2.0, cap_style='round')
        foreign[int(t.GetLayer())].append(seg)
# board edge
edges = []
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        s = d.GetStart(); e = d.GetEnd()
        edges.append(LineString([(s.x / NM, s.y / NM), (e.x / NM, e.y / NM)]))
edge_u = unary_union(edges)
# screw keepouts
screw = [Point(x, y).buffer(2.6) for x, y in [(10.5,10.5),(47.5,10.5),(10.5,47.5),(47.5,47.5)]]
# keep away from the RF corridor and the crystal area
keep = [box(43.5, 18.5, 58.0, 25.5), box(5.5, 20.0, 15.5, 27.5)]
# footprint-local rule areas (connector / card-slot keepouts)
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
                    keep.append(pg if pg.is_valid else pg.buffer(0))
        except Exception:
            pass

allpad_u = unary_union(allpad)
foreign_u = {k: unary_union(v) for k, v in foreign.items()}
clear = 0.2
via_r = 0.3
via_drill_r = 0.15

def ok(x, y):
    pt = Point(x, y)
    # inside board with edge clearance 0.5
    if edge_u.distance(pt) < 0.5 + via_r + 0.05:
        return False
    for s in screw:
        if s.distance(pt) < via_r + 0.05:
            return False
    for k in keep:
        if k.distance(pt) < via_r + 0.05:
            return False
    if allpad_u.distance(pt) < via_r + 0.05:      # never inside/over any pad or existing via
        return False
    for layer in foreign_u:
        if foreign_u[layer].distance(pt) < via_r + clear + 0.03:
            return False
    for (hx, hy, hr) in holes:
        if math.hypot(hx - x, hy - y) < hr + via_drill_r + 0.25 + 0.03:
            return False
    return True

placed = []
step = 3.0
ys = [3.0 + i * step for i in range(int((55.0 - 3.0) / step) + 1)]
xs = ys
for y in ys:
    for x in xs:
        if not ok(x, y):
            continue
        if any(math.hypot(x - px, y - py) < 3.0 for px, py in placed):
            continue
        placed.append((x, y))
        add_via(b, 'GND', (round(x, 3), round(y, 3)))
print("stitching vias placed:", len(placed))
save(b, B)
json.dump(placed, open('generated/pcb/stitch_vias.json', 'w'))
