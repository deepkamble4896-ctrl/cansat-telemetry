"""Step 3 (v2): connect every SMD +3V3 and GND pad to its inner plane."""
import pcbnew
import math
import json

B = 'full/cansat.kicad_pcb'
NM = 1_000_000
OCT = [(0, 17), (0, 41), (17, 58), (41, 58), (58, 41), (58, 17), (41, 0), (17, 0)]
KEEP_OUT_CIRCLES = [(10.5, 10.5, 2.6), (47.5, 10.5, 2.6), (10.5, 47.5, 2.6), (47.5, 47.5, 2.6)]
RF_F = (44.0, 20.8, 58.0, 23.4)
RF_B = (43.5, 18.5, 58.0, 25.5)
CRYST_F = (6.2, 21.3, 12.5, 25.9)
CRYST_B = (5.5, 20.0, 15.5, 22.5)
CLR = 0.20
VIA_R = 0.30

board = pcbnew.LoadBoard(B)

def point_in_oct(x, y):
    for i in range(len(OCT)):
        x1, y1 = OCT[i]; x2, y2 = OCT[(i + 1) % len(OCT)]
        ex, ey = x2 - x1, y2 - y1
        cross_int = ex * (29.0 - y1) - ey * (29.0 - x1)
        cross_pt = ex * (y - y1) - ey * (x - x1)
        if cross_int * cross_pt < 0: return False
    return True

def inside_rect(x, y, r): return r[0] <= x <= r[2] and r[1] <= y <= r[3]

def dist_pp(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0: return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

def seg_seg_int(a, b, c, d):
    def ccw(p, q, r): return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])
    o1, o2 = ccw(a, b, c), ccw(a, b, d)
    o3, o4 = ccw(c, d, a), ccw(c, d, b)
    if (o1 > 0) != (o2 > 0) and (o3 > 0) != (o4 > 0): return True
    def on(p, q, r): return min(p[0], r[0]) <= q[0] <= max(p[0], r[0]) and min(p[1], r[1]) <= q[1] <= max(p[1], r[1])
    if abs(o1) < 1e-12 and on(a, c, b): return True
    if abs(o2) < 1e-12 and on(a, d, b): return True
    if abs(o3) < 1e-12 and on(c, a, d): return True
    if abs(o4) < 1e-12 and on(c, b, d): return True
    return False

pads_list = []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        pos = p.GetPosition()
        px, py = pos.x / NM, pos.y / NM
        w, h = p.GetSizeX() / NM, p.GetSizeY() / NM
        rad = math.hypot(w, h) / 2.0
        side = 'F' if p.GetLayerSet().Contains(pcbnew.F_Cu) else 'B'
        pads_list.append({'ref': ref, 'pin': p.GetNumber(), 'x': px, 'y': py,
                          'w': w, 'h': h, 'rad': rad, 'side': side, 'net': p.GetNetname(),
                          'obj': p})

trks = []
for t in board.GetTracks():
    if type(t).__name__ == 'PCB_TRACK':
        s, e = t.GetStart(), t.GetEnd()
        trks.append({'a': (s.x / NM, s.y / NM), 'b': (e.x / NM, e.y / NM),
                     'width': t.GetWidth() / NM, 'layer': board.GetLayerName(t.GetLayer()),
                     'net': t.GetNetname()})

vias = []
for v in board.GetTracks():
    if type(v).__name__ != 'PCB_TRACK':
        pos = v.GetPosition()
        vias.append({'x': pos.x / NM, 'y': pos.y / NM, 'size': v.GetWidth(pcbnew.F_Cu) / NM,
                     'net': v.GetNetname()})

def via_ok(x, y, net, side, skip_ref=None, skip_pin=None):
    if not point_in_oct(x, y): return False
    if not (0.5 <= x <= 57.5 and 0.5 <= y <= 57.5): return False
    for cx, cy, r in KEEP_OUT_CIRCLES:
        if math.hypot(x - cx, y - cy) < r + VIA_R + CLR: return False
    for p in pads_list:
        if skip_ref and p['ref'] == skip_ref and p['pin'] == skip_pin:
            continue
        d = math.hypot(x - p['x'], y - p['y'])
        need = p['rad'] + VIA_R + CLR
        if d < need: return False
    for v in vias:
        if math.hypot(x - v['x'], y - v['y']) < v['size'] / 2.0 + VIA_R + CLR: return False
    for t in trks:
        d = dist_pp(x, y, t['a'][0], t['a'][1], t['b'][0], t['b'][1])
        if (d - t["width"] / 2.0) < VIA_R + CLR: return False
    if net == '+3V3':
        if side == 'F':
            if inside_rect(x, y, RF_F) or inside_rect(x, y, CRYST_F): return False
        else:
            if inside_rect(x, y, RF_B) or inside_rect(x, y, CRYST_B): return False
    return True

def stub_ok(ax, ay, bx, by, net, side):
    lay = 'F' if side == 'F' else 'B'
    for t in trks:
        if ('F' if t['layer'] == 'F.Cu' else 'B') != lay: continue
        if t['net'] == net: continue
        # Only reject actual crossing, not merely parallel proximity.
        if seg_seg_int((ax, ay), (bx, by), t['a'], t['b']): return False
    for p in pads_list:
        if p['net'] == net: continue
        d = dist_pp(p['x'], p['y'], ax, ay, bx, by)
        if d < p['rad'] + 0.1: return False
    for cx, cy, r in KEEP_OUT_CIRCLES:
        d = dist_pp(cx, cy, ax, ay, bx, by)
        if d < r + 0.1: return False
    if not point_in_oct(ax, ay) or not point_in_oct(bx, by): return False
    return True

def choose_via(pad, net):
    ax, ay = pad['x'], pad['y']
    side = pad['side']
    candidates = []
    for dist in (0.7, 0.9, 1.2, 1.5, 2.0, 2.5, 3.2, 4.0, 5.0, 6.0, 8.0):
        for ang in range(16):
            th = math.radians(ang * 22.5)
            candidates.append((dist, math.radians(ang * 22.5), ax + dist * math.cos(th), ay + dist * math.sin(th)))
    for dist, _, vx, vy in candidates:
        if via_ok(vx, vy, net, side, pad['ref'], pad['pin']) and stub_ok(ax, ay, vx, vy, net, side):
            return (vx, vy, dist)
    return None

results = []
failed = []
conn = board.GetConnectivity()
for fp in board.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        net = p.GetNetname()
        if net not in ('+3V3', 'GND'): continue
        drill = p.GetDrillSizeX() / NM
        if drill > 0.1: continue
        pos = p.GetPosition()
        px, py = pos.x / NM, pos.y / NM
        w, h = p.GetSizeX() / NM, p.GetSizeY() / NM
        rad = math.hypot(w, h) / 2.0
        side = 'F' if p.GetLayerSet().Contains(pcbnew.F_Cu) else 'B'
        items = conn.GetConnectedItems(p)
        if any(type(i).__name__ == 'ZONE' for i in items):
            results.append({'ref': ref, 'pin': p.GetNumber(), 'net': net, 'status': 'already'})
            continue
        pad = {'ref': ref, 'pin': p.GetNumber(), 'x': px, 'y': py, 'rad': rad, 'side': side}
        chosen = choose_via(pad, net)
        if chosen is None:
            failed.append({'ref': ref, 'pin': p.GetNumber(), 'net': net,
                           'x': round(px, 2), 'y': round(py, 2)})
            continue
        vx, vy, dist = chosen
        track_net = board.FindNet(net)
        lay = pcbnew.F_Cu if side == 'F' else pcbnew.B_Cu
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(int(round(px * NM)), int(round(py * NM))))
        t.SetEnd(pcbnew.VECTOR2I(int(round(vx * NM)), int(round(vy * NM))))
        t.SetLayer(lay)
        t.SetWidth(int(round((0.5 if net == '+3V3' else 0.2) * NM)))
        t.SetNet(track_net)
        board.Add(t)
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(int(round(vx * NM)), int(round(vy * NM))))
        v.SetWidth(int(round(0.6 * NM)))
        v.SetDrill(int(round(0.3 * NM)))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerSet(pcbnew.LSET.AllCuMask())
        v.SetNet(track_net)
        board.Add(v)
        vias.append({'x': vx, 'y': vy, 'size': 0.6, 'net': net})
        results.append({'ref': ref, 'pin': p.GetNumber(), 'net': net, 'status': 'stub+via',
                       'via': [round(vx, 2), round(vy, 2)], 'dist': dist})

pcbnew.SaveBoard(B, board)
n_stub = sum(1 for r in results if r['status'] == 'stub+via')
n_already = sum(1 for r in results if r['status'] == 'already')
print('stub+via added:', n_stub)
print('already connected:', n_already)
print('failed:', len(failed))
for f_ in failed: print('  FAILED:', f_)
with open('generated/pcb/step3_plane_connections.json', 'w') as f:
    json.dump({'connected': [r for r in results if r['status'] == 'stub+via'],
               'already': [r for r in results if r['status'] == 'already'],
               'failed': failed}, f, indent=1)
