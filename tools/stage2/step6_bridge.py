"""Bridge isolated GND pour islands to the main GND pour with GND stitching
vias (0.6/0.3): a via is placed at a free point that lies inside the pour
component of the island and inside the other layer's pour."""
import sys, math, json
sys.path.insert(0, 'tools/stage2')
from helpers import *
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union

B = 'full/cansat.kicad_pcb'
b = load(B)
NM = 1_000_000

def filled_polys(layer):
    out = []
    for z in b.Zones():
        if z.GetIsRuleArea() or int(z.GetLayer()) != int(layer):
            continue
        fl = z.GetFilledPolysList(z.GetLayer())
        for i in range(fl.OutlineCount()):
            ring = fl.Outline(i)
            pts = [(ring.CPoint(k).x / NM, ring.CPoint(k).y / NM) for k in range(ring.PointCount())]
            if len(pts) >= 3:
                pg = Polygon(pts)
                out.append(pg if pg.is_valid else pg.buffer(0))
    return out

F = filled_polys(pcbnew.F_Cu)
Bk = filled_polys(pcbnew.B_Cu)

# obstacles
pads = []; allpad = []; holes = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        pos = p.GetPosition(); x = pos.x / NM; y = pos.y / NM
        if p.HasHole():
            holes.append((x, y, max(p.GetDrillSize().x, p.GetDrillSize().y) / NM / 2))
        for layer in (int(pcbnew.F_Cu), int(pcbnew.B_Cu)):
            if p.IsOnLayer(layer):
                try:
                    eps = p.GetEffectivePolygon(int(layer), 0); ring = eps.Outline(0)
                    pts = [(ring.CPoint(k).x / NM, ring.CPoint(k).y / NM) for k in range(ring.PointCount())]
                    pg = Polygon(pts) if len(pts) >= 3 else None
                    if pg is not None and not pg.is_valid: pg = pg.buffer(0)
                except Exception:
                    bb = p.GetBoundingBox()
                    pg = box(bb.GetX() / NM, bb.GetY() / NM, (bb.GetX() + bb.GetWidth()) / NM, (bb.GetY() + bb.GetHeight()) / NM)
                if pg is not None:
                    allpad.append(pg)
                    if p.GetNetname() != 'GND':
                        pads.append((int(layer), pg))
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        pos = t.GetPosition(); x = pos.x / NM; y = pos.y / NM
        r = t.GetWidth(pcbnew.F_Cu) / NM / 2.0
        holes.append((x, y, t.GetDrill() / NM / 2.0))
        allpad.append(Point(x, y).buffer(r))
        if t.GetNetname() != 'GND':
            for layer in (int(pcbnew.F_Cu), int(pcbnew.B_Cu)):
                pads.append((layer, Point(x, y).buffer(r)))
    else:
        if t.GetNetname() == 'GND':
            continue
        s = t.GetStart(); e = t.GetEnd()
        seg = LineString([(s.x / NM, s.y / NM), (e.x / NM, e.y / NM)]).buffer(t.GetWidth() / NM / 2.0, cap_style='round')
        pads.append((int(t.GetLayer()), seg))
allpad_u = unary_union(allpad)
foreign = {int(pcbnew.F_Cu): unary_union([p for l, p in pads if l == int(pcbnew.F_Cu)]),
           int(pcbnew.B_Cu): unary_union([p for l, p in pads if l == int(pcbnew.B_Cu)])}
edges = []
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        s = d.GetStart(); e = d.GetEnd()
        edges.append(LineString([(s.x / NM, s.y / NM), (e.x / NM, e.y / NM)]))
edge_u = unary_union(edges)
keep = [Point(x, y).buffer(2.6) for x, y in [(10.5,10.5),(47.5,10.5),(10.5,47.5),(47.5,47.5)]]
# (crystal / RF corridor boxes are deliberately NOT excluded for GND vias)
for fp in b.GetFootprints():
    try: fz = list(fp.Zones())
    except Exception: fz = []
    for z in fz:
        if not z.GetIsRuleArea(): continue
        try:
            fl = z.Outline()
            for oi in range(fl.OutlineCount()):
                ring = fl.Outline(oi)
                pts = [(ring.CPoint(k).x / NM, ring.CPoint(k).y / NM) for k in range(ring.PointCount())]
                if len(pts) >= 3:
                    pg = Polygon(pts); keep.append(pg if pg.is_valid else pg.buffer(0))
        except Exception: pass
keep_u = unary_union(keep)
r_via = 0.3
existing_gnd = []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'GND':
        pos = t.GetPosition(); existing_gnd.append((pos.x / NM, pos.y / NM))

def ok(x, y):
    pt = Point(x, y); disc = pt.buffer(r_via)
    if edge_u.distance(pt) < 0.5 + r_via + 0.05: return False
    if keep_u.distance(disc) < 0.05: return False
    if allpad_u.distance(pt) < r_via + 0.05: return False
    for layer in foreign:
        if foreign[layer] is not None and foreign[layer].distance(disc) < 0.2 + 0.02: return False
    for (hx, hy, hr) in holes:
        if math.hypot(hx - x, hy - y) < 0.15 + hr + 0.25 + 0.02: return False
    for (gx, gy) in existing_gnd:
        if math.hypot(gx - x, gy - y) < 0.6: return False
    return True

# stranded GND pads from the connectivity check
import route_pass as rp
b.BuildConnectivity(); b.GetConnectivity().RecalculateRatsnest()
comps = sorted(rp.connected_components(b, 'GND'), key=len, reverse=True)
main = set(comps[0])
stranded = [key for c in comps[1:] for key in c]
print('GND components', len(comps), 'stranded pads', len(stranded))

pads_by_key = {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() == 'GND':
            pos = p.GetPosition()
            pads_by_key[(fp.GetReference(), round(pos.x / NM, 4), round(pos.y / NM, 4))] = p

placed = []
for key in stranded:
    p = pads_by_key.get(key)
    if p is None: continue
    pos = p.GetPosition(); px = pos.x / NM; py = pos.y / NM
    # island pour component on the pad's own layer (pour containing the pad center)
    cand_layers = [int(l) for l in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(l)]
    best = None
    for layer in cand_layers:
        mine = [pg for pg in (F if layer == int(pcbnew.F_Cu) else Bk) if pg.covers(Point(px, py))]
        other_list = Bk if layer == int(pcbnew.F_Cu) else F
        if not mine: continue
        own = unary_union(mine)
        other = unary_union(other_list)
        for rad in [0.3 + 0.1 * i for i in range(50)]:
            for ang in range(0, 360, 10):
                a = math.radians(ang)
                x = px + rad * math.cos(a); y = py + rad * math.sin(a)
                if not ok(x, y): continue
                pt = Point(x, y)
                if own.intersects(pt.buffer(r_via)) and other.contains(pt):
                    best = (x, y, layer)
                    break
            if best: break
        if best: break
    if not best:
        print('NO BRIDGE', key); continue
    x, y, layer = best
    add_via(b, 'GND', (round(x, 3), round(y, 3)))
    existing_gnd.append((round(x, 3), round(y, 3)))
    placed.append((key, round(x, 3), round(y, 3)))
print('bridging vias placed', len(placed))
for it in placed: print('  ', it)
json.dump(placed, open('generated/pcb/gnd_bridge_vias.json', 'w'), indent=1)
save(b, B)
