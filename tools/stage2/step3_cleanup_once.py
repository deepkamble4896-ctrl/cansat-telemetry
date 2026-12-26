"""Single-iteration cleanup: DRC the work board, delete via_dangling/track_dangling
items, save. Run repeatedly until CLEAN. Operates in-place on step3_cleanup_work.kicad_pcb.
"""
import sys, json, os, shutil, collections
sys.path.insert(0, 'tools/stage2')
import pcbnew
from helpers import drc

NM = 1_000_000
WORK = 'generated/pcb/step3_cleanup_work.kicad_pcb'
DRC_JSON = 'generated/pcb/step3_cleanup_drc.json'

b = pcbnew.LoadBoard(WORK)
tracks = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
print(f'loaded: tracks={len(tracks)} vias={len(vias)}', flush=True)

d = drc(WORK, DRC_JSON, refill=True, parity=True, save_board=False)
cnt = collections.Counter(v['type'] for v in d.get('violations', []))
print('violations:', dict(cnt), flush=True)
print('unconnected_items:', len(d.get('unconnected_items', [])), flush=True)

dang_v, dang_t = [], []
for v in d.get('violations', []):
    if v['type'] == 'via_dangling':
        for i in v['items']:
            dang_v.append((i['pos']['x'], i['pos']['y']))
    elif v['type'] == 'track_dangling':
        for i in v['items']:
            dang_t.append((i['pos']['x'], i['pos']['y']))
print('dangling vias:', len(dang_v), 'dangling tracks:', len(dang_t), flush=True)

if dang_v or dang_t:
    rv = rt = 0
    for v in vias:
        p = v.GetPosition()
        if any(abs(p.x / NM - dx) < 0.05 and abs(p.y / NM - dy) < 0.05 for dx, dy in dang_v):
            b.Remove(v)
            rv += 1
    for t in tracks:
        s, e = t.GetStart(), t.GetEnd()
        if any((abs(s.x / NM - dx) < 0.05 and abs(s.y / NM - dy) < 0.05) or
               (abs(e.x / NM - dx) < 0.05 and abs(e.y / NM - dy) < 0.05) for dx, dy in dang_t):
            b.Remove(t)
            rt += 1
    print(f'removed vias={rv} tracks={rt}', flush=True)
    ok = pcbnew.SaveBoard(WORK, b)
    print('saved', ok, os.path.getsize(WORK), flush=True)
else:
    print('CLEAN — no dangling items', flush=True)
