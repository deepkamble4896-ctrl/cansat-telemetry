import sys, json
sys.path.insert(0, 'tools/stage2')
from helpers import *
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

B = 'full/cansat.kicad_pcb'
b = load(B)
NM = 1_000_000
zones = [z for z in b.Zones() if not z.GetIsRuleArea()]
poly = {}
for z in zones:
    ps = []
    fl = z.GetFilledPolysList(z.GetLayer())
    for i in range(fl.OutlineCount()):
        r = fl.Outline(i)
        ps.append([(r.CPoint(k).x / NM, r.CPoint(k).y / NM) for k in range(r.PointCount())])
    poly[int(z.GetLayer())] = unary_union([Polygon(p) for p in ps]) if ps else None
placed = set((round(x, 3), round(y, 3)) for x, y in json.load(open('generated/pcb/stitch_vias.json')))
removed = 0
for t in list(b.GetTracks()):
    if t.GetClass() != 'PCB_VIA' or t.GetNetname() != 'GND':
        continue
    p = t.GetPosition(); x = round(p.x / NM, 3); y = round(p.y / NM, 3)
    if (x, y) not in placed:
        continue
    pt = Point(x, y)
    inF = poly.get(int(pcbnew.F_Cu)) is not None and poly[int(pcbnew.F_Cu)].contains(pt)
    inB = poly.get(int(pcbnew.B_Cu)) is not None and poly[int(pcbnew.B_Cu)].contains(pt)
    if not (inF and inB):
        b.Remove(t); removed += 1
print("removed dangling stitching vias:", removed)
save(b, B)
