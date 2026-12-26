"""Closest-miss diagnostic: for each target pad the router failed, evaluate EVERY
candidate (no early exit) and record the SET of constraints each candidate violates,
mirroring step3_b.py's checks exactly. Report, per pad, the candidate with the FEWEST
simultaneously-violated constraints (min nfail). Aggregate:
  - distribution of min nfail (1 = single blocker, >=2 = walled in)
  - for nfail==1, which constraint blocks
  - for nfail>=2, the constraint combinations
Standalone; does not modify the router or the board."""
import sys, math, json, collections
sys.path.insert(0, 'tools/stage2')
import pcbnew
import step3_b as S

NM = 1_000_000
IN = 'generated/pcb/step3_pass1c.kicad_pcb'
VIA_R = S.VIA_R; STUB_W = S.STUB_W; CLR = S.CLR; MARGIN = S.MARGIN
DIRS = S.DIRS; DISTS = S.DISTS


def collect(b):
    tracks, vias, pads = [], [], []
    for t in b.GetTracks():
        c = t.GetClass()
        if c == 'PCB_TRACK':
            s, e = t.GetStart(), t.GetEnd()
            tracks.append((s.x/NM, s.y/NM, e.x/NM, e.y/NM, t.GetNetname(), int(t.GetLayer()), t.GetWidth()/NM, t))
        elif c == 'PCB_VIA':
            p = t.GetPosition()
            vias.append((p.x/NM, p.y/NM, t.GetNetname(), t))
    for fp in b.Footprints():
        ref = fp.GetReference()
        for p in fp.Pads():
            pp = p.GetPosition(); bb = p.GetBoundingBox()
            try:
                x0, y0 = bb.GetX(), bb.GetY(); x1, y1 = x0+bb.GetWidth(), y0+bb.GetHeight()
            except Exception:
                x0, y0, x1, y1 = pp.x/NM-0.3, pp.y/NM-0.3, pp.x/NM+0.3, pp.y/NM+0.3
            ds = p.GetDrillSize()
            pads.append((ref, p.GetPadName(), p.GetNetname(), int(p.GetLayer()),
                         pp.x/NM, pp.y/NM, x0/NM, y0/NM, x1/NM, y1/NM, (ds.x, ds.y), p))
    return tracks, vias, pads


def has_stub_to_via(px, py, net, layer, trg, trv):
    for t in trg.query(px-1.6, py-1.6, px+1.6, py+1.6):
        sx, sy, ex, ey, tnet, tlayer, w, _ = t
        if tnet != net or tlayer != layer or math.hypot(ex-sx, ey-sy) > 1.5:
            continue
        if math.hypot(sx-px, sy-py) < 0.05:
            ox, oy = ex, ey
        elif math.hypot(ex-px, ey-py) < 0.05:
            ox, oy = sx, sy
        else:
            continue
        for v in trv.query(ox-0.2, oy-0.2, ox+0.2, oy+0.2):
            if v[2] == net and math.hypot(v[0]-ox, v[1]-oy) < 0.15:
                return True
    return False


def fail_set(px, py, net, layer, vx, vy, trg, trv, padg, added_tracks, added_vias):
    """Set of constraint names this candidate violates (mirror step3_b)."""
    f = set()
    if S.keepout_hit(vx, vy, VIA_R+CLR+MARGIN):
        f.add('keepout')
    if not S.outline_ok(vx, vy, VIA_R+CLR+MARGIN):
        f.add('outline')
    for q in padg.query(vx-1.6, vy-1.6, vx+1.6, vy+1.6):
        qnet = q[2]; m_q = 0.3 if qnet == net else 0.5
        if (q[6]-m_q) <= vx <= (q[8]+m_q) and (q[7]-m_q) <= vy <= (q[9]+m_q):
            f.add('pad-bbox'); break
    for v in trv.query(vx-1.0, vy-1.0, vx+1.0, vy+1.0):
        if math.hypot(v[0]-vx, v[1]-vy) < 2*VIA_R+CLR:
            f.add('via-clr'); break
    for v in added_vias:
        if math.hypot(v[0]-vx, v[1]-vy) < 2*VIA_R+CLR:
            f.add('via-clr'); break
    for t in trg.query(vx-1.0, vy-1.0, vx+1.0, vy+1.0):
        sx, sy, ex, ey, tnet, tlayer, w, _ = t
        if S.seg_point_dist(vx, vy, sx, sy, ex, ey) < w/2+VIA_R+CLR:
            f.add('track-clr'); break
    for t in added_tracks:
        if S.seg_point_dist(vx, vy, t[0], t[1], t[2], t[3]) < STUB_W/2+VIA_R+CLR:
            f.add('track-clr'); break
    # stub path
    stub_bad = False
    ns = max(2, int(math.hypot(vx-px, vy-py)/0.15))
    for i in range(ns+1):
        fr = i/ns; sxp = px+(vx-px)*fr; syp = py+(vy-py)*fr
        if S.keepout_hit(sxp, syp, STUB_W/2+MARGIN) or not S.outline_ok(sxp, syp, STUB_W/2+CLR):
            stub_bad = True; break
        for q in padg.query(sxp-0.9, syp-0.9, sxp+0.9, syp+0.9):
            if q[2] != net:
                m_q = STUB_W/2+CLR
                if (q[6]-m_q) <= sxp <= (q[8]+m_q) and (q[7]-m_q) <= syp <= (q[9]+m_q):
                    stub_bad = True; break
        if stub_bad: break
        for t in trg.query(sxp-0.8, syp-0.8, sxp+0.8, syp+0.8):
            tsx, tsy, tex, tey, tnet, tlayer, w, _ = t
            if S.seg_point_dist(sxp, syp, tsx, tsy, tex, tey) < STUB_W/2+w/2+CLR:
                stub_bad = True; break
        if stub_bad: break
        for t in added_tracks:
            if S.seg_point_dist(sxp, syp, t[0], t[1], t[2], t[3]) < STUB_W+CLR:
                stub_bad = True; break
        if stub_bad: break
        for v in trv.query(sxp-0.8, syp-0.8, sxp+0.8, syp+0.8):
            if math.hypot(v[0]-sxp, v[1]-syp) < VIA_R+STUB_W/2+CLR:
                stub_bad = True; break
        if stub_bad: break
    if stub_bad:
        f.add('stub-clr')
    return f


def main():
    b = pcbnew.LoadBoard(IN)
    tracks, vias, pads = collect(b)
    trg = S.Grid()
    for t in tracks:
        sx, sy, ex, ey, net, layer, w, _ = t; m = w/2+1.0
        trg.insert(t, min(sx, ex)-m, min(sy, ey)-m, max(sx, ex)+m, max(sy, ey)+m)
    trv = S.Grid()
    for v in vias:
        trv.insert(v, v[0]-1.0, v[1]-1.0, v[0]+1.0, v[1]+1.0)
    padg = S.Grid()
    for p in pads:
        padg.insert(p, p[6]-0.5, p[7]-0.5, p[8]+0.5, p[9]+0.5)

    targets = []
    for p in pads:
        ref, pin, net, layer, px, py, x0, y0, x1, y1, drill, _ = p
        if net not in ('GND', '+3V3') or drill != (0, 0):
            continue
        if has_stub_to_via(px, py, net, layer, trg, trv):
            continue
        targets.append(p)
    print('targets:', len(targets), flush=True)

    added_tracks, added_vias = [], []
    nfail_dist = collections.Counter()
    bind1 = collections.Counter()
    combos = collections.Counter()
    detail = []
    n_pass = n_fail = 0
    for p in targets:
        ref, pin, net, layer, px, py, x0, y0, x1, y1, drill, _ = p
        best = None  # (nfail, sorted_tuple, vx, vy, fs)
        passed_at = None
        for dist in DISTS:
            for dx, dy in DIRS:
                vx, vy = px+dx*dist, py+dy*dist
                fs = fail_set(px, py, net, layer, vx, vy, trg, trv, padg, added_tracks, added_vias)
                if not fs:
                    passed_at = (vx, vy); break
                key = (len(fs), tuple(sorted(fs)))
                if best is None or key < (best[0], best[1]):
                    best = (len(fs), tuple(sorted(fs)), vx, vy, fs)
            if passed_at:
                break
        if passed_at:
            n_pass += 1
            vx, vy = passed_at
            added_tracks.append((px, py, vx, vy)); added_vias.append((vx, vy, net))
            trg.insert((px, py, vx, vy, net, layer, STUB_W, None), min(px, vx)-0.5, min(py, vy)-0.5, max(px, vx)+0.5, max(py, vy)+0.5)
            trv.insert((vx, vy, net, None), vx-1, vy-1, vx+1, vy+1)
            continue
        n_fail += 1
        nf, _s, vx, vy, fs = best
        nfail_dist[nf] += 1
        if nf == 1:
            bind1[next(iter(fs))] += 1
        else:
            combos['+'.join(sorted(fs))] += 1
        detail.append({'ref': ref, 'pin': pin, 'net': net, 'layer': 'F.Cu' if layer == 0 else 'B.Cu',
                       'pad': [round(px, 3), round(py, 3)], 'best_via': [round(vx, 3), round(vy, 3)],
                       'min_nfail': nf, 'constraints': sorted(fs)})

    print(f'\nrecompute: pass {n_pass}, fail {n_fail}')
    print('\n=== MIN NFAIL DISTRIBUTION (fewest simultaneous blockers any candidate has) ===')
    for k in sorted(nfail_dist):
        print(f'  nfail={k}: {nfail_dist[k]} pads')
    print('\n=== BLOCKER when nfail==1 (single constraint to fix) ===')
    for k, n in bind1.most_common():
        print(f'  {k:12} {n}')
    print('\n=== CONSTRAINT COMBOS when nfail>=2 (walled in) ===')
    for k, n in combos.most_common(15):
        print(f'  {k:32} {n}')
    json.dump({'nfail_dist': dict(nfail_dist), 'bind1': dict(bind1), 'combos': dict(combos), 'detail': detail},
              open('generated/pcb/step3_closestmiss.json', 'w'), indent=1)
    print('\n-> generated/pcb/step3_closestmiss.json')


if __name__ == '__main__':
    main()
