"""Step 3 cleanup loop: iteratively DRC the cleaned board and delete every
via_dangling / track_dangling item until none remain (max 5 iterations).
Starts from generated/pcb/step3_pass1b.kicad_pcb, writes step3_pass1c.kicad_pcb.
Only deletes items the DRC itself reports as dangling (provably dead copper).
"""
import sys, json, os, shutil
sys.path.insert(0, 'tools/stage2')
import pcbnew
from helpers import drc

NM = 1_000_000
SRC = 'generated/pcb/step3_pass1b.kicad_pcb'
WORK = 'generated/pcb/step3_cleanup_work.kicad_pcb'
OUT = 'generated/pcb/step3_pass1c.kicad_pcb'
DRC_JSON = 'generated/pcb/step3_cleanup_drc.json'

shutil.copyfile(SRC, WORK)

def save_board(b, path):
    ok = pcbnew.SaveBoard(path, b)
    if not ok or not os.path.exists(path) or os.path.getsize(path) < 100000:
        raise RuntimeError('save failed: ' + path)

for it in range(5):
    b = pcbnew.LoadBoard(WORK)
    tracks, vias = [], []
    for t in b.GetTracks():
        c = t.GetClass()
        if c == 'PCB_TRACK':
            tracks.append(t)
        elif c == 'PCB_VIA':
            vias.append(t)
    print(f'iter {it}: loaded, tracks={len(tracks)} vias={len(vias)}', flush=True)

    d = drc(WORK, DRC_JSON, refill=True, parity=True, save_board=False)
    import collections
    cnt = collections.Counter(v['type'] for v in d.get('violations', []))
    print('  violations:', dict(cnt), flush=True)
    dang_v = []
    dang_t = []
    for v in d.get('violations', []):
        if v['type'] == 'via_dangling':
            for i in v['items']:
                dang_v.append((i['pos']['x'], i['pos']['y']))
        elif v['type'] == 'track_dangling':
            for i in v['items']:
                dang_t.append((i['pos']['x'], i['pos']['y']))
    print('  dangling vias:', len(dang_v), 'dangling tracks:', len(dang_t), flush=True)
    if not dang_v and not dang_t:
        print('  CLEAN — no dangling items', flush=True)
        break

    removed_v = removed_t = 0
    for v in vias:
        p = v.GetPosition()
        x, y = p.x / NM, p.y / NM
        if any(abs(x - dx) < 0.05 and abs(y - dy) < 0.05 for dx, dy in dang_v):
            b.Remove(v)
            removed_v += 1
    for t in tracks:
        s, e = t.GetStart(), t.GetEnd()
        sp = (s.x / NM, s.y / NM)
        ep = (e.x / NM, e.y / NM)
        if any((abs(sp[0] - dx) < 0.05 and abs(sp[1] - dy) < 0.05) or
               (abs(ep[0] - dx) < 0.05 and abs(ep[1] - dy) < 0.05) for dx, dy in dang_t):
            b.Remove(t)
            removed_t += 1
    print(f'  removed vias={removed_v} tracks={removed_t}', flush=True)
    save_board(b, WORK)
    if removed_v == 0 and removed_t == 0:
        print('  WARNING: DRC reports dangling but nothing matched — stopping', flush=True)
        break

shutil.copyfile(WORK, OUT)
print('final board:', OUT, os.path.getsize(OUT), 'bytes', flush=True)
b = pcbnew.LoadBoard(OUT)
nt = sum(1 for _ in b.GetTracks())
print('final track items:', nt, flush=True)
