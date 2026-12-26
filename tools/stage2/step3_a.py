"""Step 3 Phase A: cleanup of invalid copper from the partial step-3 run +
orphaned stage-2 stitching vias.

Removes:
  A1. bad GND track uuid d2392c32-... (2.5 mm near U501; causes both clearance errors)
  A2. 95 dangling GND vias (old stage-2 stitching, touch only In1 = 1 layer)
  A3. 3 vias inside J401 keepout strips (items_not_allowed errors)
  A4. the 3 stub tracks belonging to those keepout vias

Gate: a freshly created via (helpers.add_via, AllCuMask) must span all 4 copper layers.
Saves result to generated/pcb/step3_pass1.kicad_pcb (real board untouched).
"""
import sys, json
sys.path.insert(0, 'tools/stage2')
import pcbnew
from helpers import load, save, add_via

NM = 1_000_000
BOARD = 'full/cansat.kicad_pcb'
PASS1 = 'generated/pcb/step3_pass1.kicad_pcb'
TOL = 0.02

b = load(BOARD)
print('board loaded', flush=True)

# ---- GATE: new via must span all 4 copper layers ----
nv = add_via(b, 'GND', (20.0, 20.0))
seq = sorted(int(x) for x in nv.GetLayerSet().Seq())
print('gate: new via layer seq =', seq, flush=True)
b.Remove(nv)
if seq != [0, 2, 4, 6]:
    print('GATE FAILED — aborting, no edits', flush=True)
    sys.exit(2)
print('gate OK: new vias span F.Cu+B.Cu+In1.Cu+In2.Cu', flush=True)

# ---- load target lists from baseline DRC json ----
d = json.load(open('generated/pcb/drc_4l_baseline.json'))
dangle = []
ko_via = []
for v in d['violations']:
    if v['type'] == 'via_dangling':
        for it in v['items']:
            dangle.append((it['pos']['x'], it['pos']['y'], it.get('description', '')))
    elif v['type'] == 'items_not_allowed':
        for it in v['items']:
            ko_via.append((it['pos']['x'], it['pos']['y'], it.get('description', '')))
print('via_dangling items:', len(dangle), flush=True)
print('items_not_allowed items:', flush=True)
for x, y, desc in ko_via:
    print('   ko:', x, y, desc[:80], flush=True)
print('dangling sample precision:', dangle[:3], flush=True)

dangle_pos = sorted(set((round(x, 3), round(y, 3)) for x, y, _ in dangle))
ko_pos = [(x, y) for x, y, desc in ko_via if 'via' in desc.lower() or 'Pad' not in desc]
# keepout items: the violating item is the via; keep all positions, match against vias only
ko_pos = [(x, y) for x, y, _ in ko_via]

# keepout stub tracks (endpoint pairs) — from earlier diagnostics
ko_tracks = [
    ((19.2, 41.394), (18.705025, 41.889075), 'GND'),
    ((24.55, 47.0), (25.044975, 47.494975), 'GND'),
    ((26.45, 47.0), (27.15, 47.0), '+3V3'),
]
BAD_UUID = 'd2392c32-c3e6-4ba4-81e3-298c6b343c09'

# ---- collect tracks/vias ----
tracks, vias = [], []
for t in b.GetTracks():
    c = t.GetClass()
    if c == 'PCB_TRACK':
        tracks.append(t)
    elif c == 'PCB_VIA':
        vias.append(t)
print('before: tracks', len(tracks), 'vias', len(vias), flush=True)

removed = {'bad_track': 0, 'dangling': 0, 'ko_via': 0, 'ko_track': 0}

for v in vias:
    p = v.GetPosition()
    x, y = p.x / NM, p.y / NM
    net = v.GetNetname()
    if any(abs(x - kx) < TOL and abs(y - ky) < TOL for kx, ky in ko_pos):
        b.Remove(v)
        removed['ko_via'] += 1
        print('  rm ko via', round(x, 3), round(y, 3), net, flush=True)
        continue
    if net == 'GND' and any(abs(x - dx) < TOL and abs(y - dy) < TOL for dx, dy in dangle_pos):
        b.Remove(v)
        removed['dangling'] += 1

for t in tracks:
    s, e = t.GetStart(), t.GetEnd()
    sp = (s.x / NM, s.y / NM)
    ep = (e.x / NM, e.y / NM)
    net = t.GetNetname()
    try:
        u = t.GetUuid().AsStr()
    except Exception:
        u = ''
    if u == BAD_UUID:
        b.Remove(t)
        removed['bad_track'] += 1
        print('  rm bad track uuid', sp, '->', ep, flush=True)
        continue
    # geometry fallback: bad track (14.26,8.49)<->(12.492,6.722) GND
    e1 = (abs(sp[0] - 14.26) < 0.03 and abs(sp[1] - 8.49) < 0.03)
    e2 = (abs(ep[0] - 14.26) < 0.03 and abs(ep[1] - 8.49) < 0.03)
    o1 = (abs(sp[0] - 12.492) < 0.03 and abs(sp[1] - 6.722) < 0.03)
    o2 = (abs(ep[0] - 12.492) < 0.03 and abs(ep[1] - 6.722) < 0.03)
    if net == 'GND' and ((e1 and o2) or (e2 and o1)):
        b.Remove(t)
        removed['bad_track'] += 1
        print('  rm bad track geom', sp, '->', ep, flush=True)
        continue
    for (p1, p2, n2) in ko_tracks:
        if net != n2:
            continue
        fwd = (abs(sp[0] - p1[0]) < 0.03 and abs(sp[1] - p1[1]) < 0.03
               and abs(ep[0] - p2[0]) < 0.03 and abs(ep[1] - p2[1]) < 0.03)
        rev = (abs(sp[0] - p2[0]) < 0.03 and abs(sp[1] - p2[1]) < 0.03
               and abs(ep[0] - p1[0]) < 0.03 and abs(ep[1] - p1[1]) < 0.03)
        if fwd or rev:
            b.Remove(t)
            removed['ko_track'] += 1
            print('  rm ko track', sp, '->', ep, net, flush=True)
            break

print('removed:', removed, flush=True)
expected = {'bad_track': 1, 'dangling': len(dangle_pos), 'ko_via': len(ko_pos), 'ko_track': 3}
print('expected:', expected, flush=True)
if removed != expected:
    print('WARNING: removal counts differ from expected — inspect before trusting pass1', flush=True)

tracks_after = sum(1 for _ in b.GetTracks())
print('after: total track items', tracks_after, flush=True)
save(b, PASS1)
print('saved', PASS1, flush=True)
