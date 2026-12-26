"""Step 3 Phase C (route-out).

Connect the SMD GND/+3V3 pads that could NOT host a via (dense QFP / decoupling-cap
fields, tight track clearance) by routing a straight stub from the pad centre to an
EXISTING same-net via within ROUTE_MAX mm, provided the path clears every obstacle.

No new vias are placed, so the pad-side keep-out / via-size rules are not triggered.
Clearance logic mirrors step3_b: only DIFFERENT-net copper needs clearance; same-net
proximity is electrically and DRC-legal, so same-net tracks/vias/pads are exempt.

Pads inside a keep-out (C403.1/C403.2) are left unconnected per the user constraint
"vias/planes stay out of the keep-out".
"""
import sys, json, math
sys.path.insert(0, 'tools/stage2')
import pcbnew
from helpers import add_track
import step3_b as sb

IN      = 'generated/pcb/step3_stubs4.kicad_pcb'
OUT     = 'generated/pcb/step3_stubs5.kicad_pcb'
RESULT  = 'generated/pcb/step3_stubs5_result.json'
DRC_SRC = 'generated/pcb/step3_stubs4_drc.json'
ROUTE_MAX = 4.5                                   # mm, longest pad->via stub we will add
NM, STUB_W, CLR, MARGIN, VIA_R = sb.NM, sb.STUB_W, sb.CLR, sb.MARGIN, sb.VIA_R
KEEP_OUT = {('C403', '1'), ('C403', '2')}         # inside keep-out: leave unconnected

b = pcbnew.LoadBoard(IN)
print('loaded', IN, flush=True)

# ---- geometry (identical collection to step3_b) ----
tracks, vias, pads = [], [], []
for t in b.GetTracks():
    c = t.GetClass()
    if c == 'PCB_TRACK':
        s, e = t.GetStart(), t.GetEnd()
        tracks.append((s.x/NM, s.y/NM, e.x/NM, e.y/NM, t.GetNetname(),
                       int(t.GetLayer()), t.GetWidth()/NM, t))
    elif c == 'PCB_VIA':
        p = t.GetPosition()
        vias.append((p.x/NM, p.y/NM, t.GetNetname(), t))
for fp in b.Footprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        pp = p.GetPosition()
        bb = p.GetBoundingBox()
        try:
            x0, y0 = bb.GetX(), bb.GetY()
            x1, y1 = x0 + bb.GetWidth(), y0 + bb.GetHeight()
        except Exception:
            x0, y0, x1, y1 = pp.x/NM-0.3, pp.y/NM-0.3, pp.x/NM+0.3, pp.y/NM+0.3
        ds = p.GetDrillSize()
        pads.append((ref, p.GetPadName(), p.GetNetname(), int(fp.GetLayer()),
                     pp.x/NM, pp.y/NM, x0/NM, y0/NM, x1/NM, y1/NM, (ds.x, ds.y), p))
print('tracks', len(tracks), 'vias', len(vias), 'pads', len(pads), flush=True)

trg = sb.Grid()
for t in tracks:
    sx, sy, ex, ey, net, layer, w, _ = t
    m = w/2 + 1.0
    trg.insert(t, min(sx,ex)-m, min(sy,ey)-m, max(sx,ex)+m, max(sy,ey)+m)
trv = sb.Grid()
for v in vias:
    trv.insert(v, v[0]-1.0, v[1]-1.0, v[0]+1.0, v[1]+1.0)
padg = sb.Grid()
for p in pads:
    padg.insert(p, p[6]-0.5, p[7]-0.5, p[8]+0.5, p[9]+0.5)

pad_by_key = {(p[0], str(p[1])): p for p in pads}


def path_clear(px, py, vx, vy, net, layer):
    """Straight stub (px,py)->(vx,vy) on `layer`; True if it clears all obstacles."""
    L = math.hypot(vx-px, vy-py)
    if L < 0.2:
        return False
    n = max(2, int(L/0.12) + 1)
    hw = STUB_W/2
    for i in range(n+1):
        f = i/n
        sx = px + (vx-px)*f
        sy = py + (vy-py)*f
        if sb.keepout_hit(sx, sy, hw + MARGIN):
            return False
        if not sb.outline_ok(sx, sy, hw + CLR):
            return False
        for q in padg.query(sx-1.2, sy-1.2, sx+1.2, sy+1.2):
            if q[2] == net or q[3] != layer:
                continue
            mq = hw + CLR
            if (q[6]-mq) <= sx <= (q[8]+mq) and (q[7]-mq) <= sy <= (q[9]+mq):
                return False
        for tr in trg.query(sx-1.6, sy-1.6, sx+1.6, sy+1.6):
            tsx, tsy, tex, tey, tnet, tlayer, w, _ = tr
            if tnet == net or tlayer != layer:
                continue
            if sb.seg_point_dist(sx, sy, tsx, tsy, tex, tey) < hw + w/2 + CLR:
                return False
        for v in trv.query(sx-1.0, sy-1.0, sx+1.0, sy+1.0):
            if v[2] == net:
                continue
            if math.hypot(v[0]-sx, v[1]-sy) < VIA_R + hw + CLR:
                return False
    return True


import re
_drc = json.load(open(DRC_SRC))
_targets = {}
for _u in _drc.get('unconnected_items', []):
    for _it in _u.get('items', []):
        _m = re.match(r'Pad (\S+) \[(.*?)\] of (\S+)', _it.get('description', ''))
        if _m:
            _pin, _net, _ref = _m.group(1), _m.group(2), _m.group(3)
            if _net in ('GND', '+3V3'):
                _targets[(_ref, _pin)] = _net
failed = [{'ref': r, 'pin': p, 'net': n} for (r, p), n in sorted(_targets.items())]
print('DRC power pads to route out:', len(failed), flush=True)

results, n_ok, n_fail, n_skip = [], 0, 0, 0
for r in failed:
    ref, pin, net = r['ref'], str(r['pin']), r['net']
    if (ref, pin) in KEEP_OUT:
        results.append({'ref':ref,'pin':pin,'net':net,'status':'skip','reason':'inside keep-out'})
        n_skip += 1
        continue
    p = pad_by_key.get((ref, pin))
    if p is None:
        results.append({'ref':ref,'pin':pin,'net':net,'status':'skip','reason':'pad-not-found'})
        n_skip += 1
        continue
    net2, layer, px, py = p[2], p[3], p[4], p[5]
    cands = []
    for v in trv.query(px-ROUTE_MAX, py-ROUTE_MAX, px+ROUTE_MAX, py+ROUTE_MAX):
        if v[2] != net2:
            continue
        d = math.hypot(v[0]-px, v[1]-py)
        if 0.3 <= d <= ROUTE_MAX:
            cands.append((d, v[0], v[1]))
    cands.sort()
    done, reason = False, 'no same-net via within %.1fmm' % ROUTE_MAX
    for d, vx, vy in cands:
        if path_clear(px, py, vx, vy, net2, layer):
            add_track(b, net2, layer, (px, py), (vx, vy), STUB_W)
            results.append({'ref':ref,'pin':pin,'net':net2,'status':'ok',
                            'via':[round(vx,3),round(vy,3)],'len_mm':round(d,3)})
            n_ok += 1
            done = True
            break
        reason = 'path blocked (clearance/keepout)'
    if not done:
        results.append({'ref':ref,'pin':pin,'net':net2,'status':'FAIL','reason':reason,'n_cand':len(cands)})
        n_fail += 1

print('route-out: connected', n_ok, '| still-fail', n_fail, '| skipped(keepout/missing)', n_skip, flush=True)
b.Save(OUT)
json.dump({'in':IN,'out':OUT,'route_max':ROUTE_MAX,'connected':n_ok,'fail':n_fail,
           'skip':n_skip,'results':results}, open(RESULT,'w'), indent=1)
print('saved', OUT, 'and', RESULT, flush=True)