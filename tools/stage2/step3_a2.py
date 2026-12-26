"""Step 3 Phase A (final): cleanup from the PRISTINE board.

Deletions (all verified against baseline DRC + board geometry):
  1. bad GND track (14.26,8.49)<->(12.492,6.722)  [clearance errors]
  2. orphan GND via (12.492233,6.722233)          [only connection was #1]
  3. 95 pure-orphan dangling GND vias             [verified: no track/pad within 0.06]
  4. 3 vias inside J401 keepout + their 3 stub tracks [items_not_allowed]
  5. 7 broken orphan stub tracks (unconnected in pass-1 DRC; nets re-routed later):
       GND    B.Cu (29.925,34)->(24.925,34)
       GND    F.Cu (31.1,20.8)->(30.453284,20.532122)
       VBUS   F.Cu (7.355,31.6)->(8.7,31.6)
       +3V3   B.Cu (15.475,21.6)->(16.111396,22.236396)
       +3V3   F.Cu (30.575,25.8)->(31.425,25.8)
       SD_MISO F.Cu (21.25,41.394)->(21.73,42.455)
       VBAT_SYS B.Cu (27.775,28.6)->(27.95,30.6)
Saves to generated/pcb/step3_pass1b.kicad_pcb (pristine board untouched).
"""
import sys, json
sys.path.insert(0, 'tools/stage2')
import pcbnew
from helpers import load, save, add_via

NM = 1_000_000
BOARD = 'full/cansat.kicad_pcb'
PASS1 = 'genera..._pcb'
TOL = 0.03

b = load(BOARD)
print('board loaded', flush=True)

# GATE: new via must span all 4 copper layers
nv = add_via(b, 'GND', (20.0, 20.0))
seq = sorted(int(x) for x in nv.GetLayerSet().Seq())
b.Remove(nv)
if seq != [0, 2, 4, 6]:
    print('GATE FAILED — aborting, no edits', flush=True)
    sys.exit(2)
print('gate OK: new vias span all 4 copper layers', flush=True)

# --- target lists ---
d = json.load(open('generated/pcb/drc_4l_baseline.json'))
dangle_pos = sorted(set((round(it['pos']['x'], 3), round(it['pos']['y'], 3))
    for v in d['violations'] if v['type'] == 'via_dangling' for it in v['items']))
ko_via_pos = [(18.705025, 41.889075), (25.044975, 47.494975), (27.15, 47.0)]
ko_track_pairs = [
    ((19.2, 41.394), (18.705025, 41.889075), 'GND'),
    ((24.55, 47.0), (25.044975, 47.494975), 'GND'),
    ((26.45, 47.0), (27.15, 47.0), '+3V3'),
]
bad_track = ((14.26, 8.49), (12.492, 6.722), 'GND')
orphan_via = (12.492233, 6.722233, 'GND')
orphan_tracks = [
    ((29.925, 34.0), (24.925, 34.0), 'GND'),
    ((31.1, 20.8), (30.453284, 20.532122), 'GND'),
    ((7.355, 31.6), (8.7, 31.6), 'VBUS'),
    ((15.475, 21.6), (16.111396, 22.236396), '+3V3'),
    ((30.575, 25.8), (31.425, 25.8), '+3V3'),
    ((21.25, 41.394), (21.73, 42.455), 'SD_MISO'),
    ((27.775, 28.6), (27.95, 30.6), 'VBAT_SYS'),
]
print('dangling positions:', len(dangle_pos), flush=True)

tracks, vias = [], []
for t in b.GetTracks():
    c = t.GetClass()
    if c == 'PCB_TRACK':
        tracks.append(t)
    elif c == 'PCB_VIA':
        vias.append(t)
print('before: tracks', len(tracks), 'vias', len(vias), flush=True)

def endpoints_match(sp, ep, p1, p2):
    fwd = (abs(sp[0]-p1[0]) < TOL and abs(sp[1]-p1[1]) < TOL
           and abs(ep[0]-p2[0]) < TOL and abs(ep[1]-p2[1]) < TOL)
    rev = (abs(sp[0]-p2[0]) < TOL and abs(sp[1]-p2[1]) < TOL
           and abs(ep[0]-p1[0]) < TOL and abs(ep[1]-p1[1]) < TOL)
    return fwd or rev

removed = {'bad_track': 0, 'orphan_via': 0, 'dangling': 0, 'ko_via': 0,
           'ko_track': 0, 'orphan_track': 0}

for v in vias:
    p = v.GetPosition()
    x, y = p.x / NM, p.y / NM
    net = v.GetNetname()
    if abs(x - orphan_via[0]) < 0.01 and abs(y - orphan_via[1]) < 0.01 and net == orphan_via[2]:
        b.Remove(v); removed['orphan_via'] += 1
        print('  rm orphan via', round(x, 3), round(y, 3), net, flush=True)
        continue
    if any(abs(x - kx) < TOL and abs(y - ky) < TOL for kx, ky in ko_via_pos):
        b.Remove(v); removed['ko_via'] += 1
        print('  rm ko via', round(x, 3), round(y, 3), net, flush=True)
        continue
    if net == 'GND' and any(abs(x - dx) < 0.02 and abs(y - dy) < 0.02 for dx, dy in dangle_pos):
        b.Remove(v); removed['dangling'] += 1

for t in tracks:
    s, e = t.GetStart(), t.GetEnd()
    sp = (s.x / NM, s.y / NM)
    ep = (e.x / NM, e.y / NM)
    net = t.GetNetname()
    if net == bad_track[2] and endpoints_match(sp, ep, bad_track[0], bad_track[1]):
        b.Remove(t); removed['bad_track'] += 1
        print('  rm bad track', sp, '->', ep, flush=True)
        continue
    hit = False
    for (p1, p2, n2) in ko_track_pairs:
        if net == n2 and endpoints_match(sp, ep, p1, p2):
            b.Remove(t); removed['ko_track'] += 1
            print('  rm ko track', sp, '->', ep, net, flush=True)
            hit = True
            break
    if hit:
        continue
    for (p1, p2, n2) in orphan_tracks:
        if net == n2 and endpoints_match(sp, ep, p1, p2):
            b.Remove(t); removed['orphan_track'] += 1
            print('  rm orphan track', sp, '->', ep, net, flush=True)
            break

print('removed:', removed, flush=True)
expected = {'bad_track': 1, 'orphan_via': 1, 'dangling': len(dangle_pos),
            'ko_via': 3, 'ko_track': 3, 'orphan_track': 7}
print('expected:', expected, flush=True)
if removed != expected:
    print('WARNING: counts differ from expected', flush=True)

import os
OUT = r'D:/eda_projects/cansat/generated/pcb/step3_pass1b.kicad_pcb'
ok = pcbnew.SaveBoard(OUT, b)
print('SaveBoard returned:', ok, flush=True)
print('exists:', os.path.exists(OUT), 'size:', os.path.getsize(OUT) if os.path.exists(OUT) else -1, flush=True)
print('dir:', sorted(os.listdir('generated/pcb')), flush=True)
if not os.path.exists(OUT) or os.path.getsize(OUT) < 100000:
    print('SAVE FAILED — board not written', flush=True)
    sys.exit(3)
print('saved', OUT, flush=True)
