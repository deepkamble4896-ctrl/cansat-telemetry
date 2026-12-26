"""For any remaining isolated GND pads (pour island around the pad too small
for a via), find a nearby free spot in the other layer's GND pour, route a
short 0.2 mm GND track from the pad to it and place a GND via there."""
import sys, math, json
sys.path.insert(0, 'tools/stage2')
from helpers import *
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union

B = 'full/cansat.kicad_pcb'
b = load(B)
NM = 1_000_000

def fills(layer):
    out = []
    for z in b.Zones():
        if z.GetIsRuleArea() or int(z.GetLayer()) != int(layer):
            continue
        fl = z.GetFilledPolysList(z.GetLayer())
        for i in range(fl.OutlineCount()):
            r = fl.Outline(i)
            pts = [(r.CPoint(k).x / NM, r.CPoint(k).y / NM) for k in range(r.PointCount())]
            if len(pts) >= 3:
                pg = Polygon(pts)
                out.append(pg if pg.is_valid else pg.buffer(0))
    return out

F = fills(pcbnew.F_Cu); Bk = fills(pcbnew.B_Cu)
F_u = unary_union(F); Bk_u = unary_union(Bk)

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
gnd_vias = []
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
            gnd_vias.append((x, y))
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
w = 0.2

def via_ok(x, y):
    pt = Point(x, y); disc = pt.buffer(r_via)
    if edge_u.distance(pt) < 0.5 + r_via + 0.05: return False
    if keep_u.distance(disc) < 0.05: return False
    if allpad_u.distance(pt) < r_via + 0.05: return False
    for layer in foreign:
        if foreign[layer] is not None and foreign[layer].distance(disc) < 0.2 + 0.02: return False
    for (hx, hy, hr) in holes:
        if math.hypot(hx - x, hy - y) < 0.15 + hr + 0.25 + 0.02: return False
    for (gx, gy) in gnd_vias:
        if math.hypot(gx - x, gy - y) < 0.6: return False
    return True

def track_ok(pts, layer):
    fl = foreign[layer]
    for a, c in zip(pts[:-1], pts[1:]):
        seg = LineString([a, c]).buffer(w / 2.0, cap_style='round')
        if keep_u.intersects(seg): return False
        if edge_u.distance(seg) < 0.5: return False
        if fl is not None and fl.distance(seg) < 0.2 + 0.02: return False
    return True

import route_pass as rp
b.BuildConnectivity(); b.GetConnectivity().RecalculateRatsnest()
comps = sorted(rp.connected_components(b, 'GND'), key=len, reverse=True)
stranded = [key for c in comps[1:] for key in c]
print('GND components', len(comps), 'stranded', len(stranded))
pads_by_key = {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() == 'GND':
            pos = p.GetPosition()
            pads_by_key[(fp.GetReference(), round(pos.x / NM, 4), round(pos.y / NM, 4))] = p

done = []
for key in stranded:
    p = pads_by_key.get(key)
    if p is None: continue
    pos = p.GetPosition(); px = pos.x / NM; py = pos.y / NM
    onF = p.IsOnLayer(pcbnew.F_Cu)
    layer = int(pcbnew.F_Cu) if onF else int(pcbnew.B_Cu)
    other_u = Bk_u if onF else F_u
    best = None
    for rad in [0.5 + 0.1 * i for i in range(40)]:
        for ang in range(0, 360, 10):
            a = math.radians(ang)
            x = px + rad * math.cos(a); y = py + rad * math.sin(a)
            if not via_ok(x, y): continue
            if not other_u.contains(Point(x, y)): continue
            for pts in ([(px, py), (x, y)], [(px, py), (x, py), (x, y)], [(px, py), (px, y), (x, y)]):
                if track_ok(pts, layer):
                    best = (x, y, pts); break
            if best: break
        if best: break
    if not best:
        print('NO ESCAPE', key); continue
    x, y, pts = best
    for a, c in zip(pts[:-1], pts[1:]):
        add_track(b, 'GND', layer, (round(a[0], 4), round(a[1], 4)), (round(c[0], 4), round(c[1], 4)), w)
    add_via(b, 'GND', (round(x, 3), round(y, 3)))
    gnd_vias.append((x, y))
    done.append((key, round(x, 3), round(y, 3)))
    print('escaped', key, '-> via', round(x, 3), round(y, 3), pts)
json.dump(done, open('generated/pcb/gnd_escape.json', 'w'), indent=1)
save(b, B)
print('escaped', len(done))
