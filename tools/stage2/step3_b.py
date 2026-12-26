"""Step 3 Phase B: connect every SMD +3V3 / GND pad to its plane with a short
stub track + 4-layer via.

Target set: SMD pads (no drill) on net GND or +3V3 that do NOT already have a
"stub-to-via" (a <=1.5 mm track on the pad's layer, one end at the pad center,
other end at a via of the same net).

Via placement: 16 directions x 5 distances; first candidate passing ALL
constraints wins:
  - outside J401 antenna keepout strips + top_keepout rect + screw-head circles
    (expanded by via_r + clearance + margin)
  - inside board outline octagon |x-29|+|y-29| <= 41 (margin applied)
  - outside every pad bbox expanded by 0.3 (no vias inside pads, incl. own)
  - >= 0.8 mm from every existing via (and stubs added so far)
  - >= 0.75 mm from every track centerline (worst-case 0.5 mm width)
  - stub track samples clear of tracks/vias/pads/keepouts/outline

Writes generated/pcb/step3_stubs.kicad_pcb + step3_stubs_result.json.
Input board: generated/pcb/step3_pass1c.kicad_pcb (after cleanup).
"""
import sys, json, math, os, shutil
sys.path.insert(0, 'tools/stage2')
import pcbnew
from helpers import add_track, add_via

NM = 1_000_000
IN = 'generated/pcb/step3_pass1c.kicad_pcb'
OUT = 'generated/pcb/step3_stubs.kicad_pcb'
RESULT = 'generated/pcb/step3_stubs_result.json'

VIA_R = 0.3
VIA_W = 0.6
DRILL = 0.3
STUB_W = 0.25
CLR = 0.2
MARGIN = 0.05

# ---- keepout geometry (extracted from board) ----
# J401 antenna keepout strips (F.Cu zones; treat all layers for safety)
J401_STRIPS = [
    (17.85, 41.844, 18.60, 45.094),
    (17.85, 46.294, 18.60, 49.894),
    (18.95, 47.694, 19.65, 55.294),
    (28.00, 56.094, 30.55, 57.444),
    (19.65, 46.394, 28.35, 47.994),
]
TOP_KO = (54.70, 21.12, 56.79, 23.02)  # x0,y0,x1,y1
SCREWS = [(47.5, 47.5), (47.5, 10.5), (10.5, 47.5), (10.5, 10.5)]  # r=2.6
SCREW_R = 2.6
OUTLINE_K = 41.0  # |x-29|+|y-29| <= 41

DIRS = [(math.cos(math.radians(i * 15.0)), math.sin(math.radians(i * 15.0))) for i in range(24)]
DISTS = [0.7, 0.9, 1.2, 1.6, 2.1, 2.7, 3.4]


def rect_expanded_hit(x, y, r, m):
    x0, y0, x1, y1 = r
    return (x0 - m) <= x <= (x1 + m) and (y0 - m) <= y <= (y1 + m)


def keepout_hit(x, y, m):
    for s in J401_STRIPS:
        if rect_expanded_hit(x, y, s, m):
            return True
    if rect_expanded_hit(x, y, TOP_KO, m):
        return True
    for cx, cy in SCREWS:
        if math.hypot(x - cx, y - cy) <= SCREW_R + m:
            return True
    return False


def outline_ok(x, y, m):
    return abs(x - 29.0) + abs(y - 29.0) <= OUTLINE_K - m


def seg_point_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


class Grid:
    """Uniform spatial grid, cell=2 mm."""
    CELL = 2.0

    def __init__(self):
        self.cells = {}

    def _keys(self, x0, y0, x1, y1):
        c = self.CELL
        ix0, iy0 = int(math.floor(x0 / c)), int(math.floor(y0 / c))
        ix1, iy1 = int(math.floor(x1 / c)), int(math.floor(y1 / c))
        for ix in range(ix0, ix1 + 1):
            for iy in range(iy0, iy1 + 1):
                yield (ix, iy)

    def insert(self, item, x0, y0, x1, y1):
        for k in self._keys(x0, y0, x1, y1):
            self.cells.setdefault(k, []).append(item)

    def query(self, x0, y0, x1, y1):
        seen = set()
        out = []
        for k in self._keys(x0, y0, x1, y1):
            for it in self.cells.get(k, ()):
                if id(it) not in seen:
                    seen.add(id(it))
                    out.append(it)
        return out


def main():
    global VIA_R, VIA_W, DRILL, IN
    import sys as _sys
    _args = _sys.argv[1:]
    _dry = False
    _i = 0
    _out = OUT
    _res = RESULT
    while _i < len(_args):
        if _args[_i] == '--via' and _i + 2 < len(_args):
            VIA_W = float(_args[_i + 1]); DRILL = float(_args[_i + 2]); VIA_R = VIA_W / 2
            _i += 3
        elif _args[_i] == '--in' and _i + 1 < len(_args):
            IN = _args[_i + 1]; _i += 2
        elif _args[_i] == '--dry':
            _dry = True; _i += 1
        elif _args[_i] == '--out' and _i + 1 < len(_args):
            _out = _args[_i + 1]; _i += 2
        elif _args[_i] == '--res' and _i + 1 < len(_args):
            _res = _args[_i + 1]; _i += 2
        else:
            _i += 1
    print(f'via {VIA_W}/{DRILL} dry={_dry}', flush=True)
    b = pcbnew.LoadBoard(IN)
    print('loaded', IN, flush=True)

    # ---- collect geometry ----
    tracks = []   # (sx,sy,ex,ey,net,layer,w, obj)
    vias = []     # (x,y,net,obj)
    pads = []     # (ref,pin,net,layer,x,y,bx0,by0,bx1,by1,drill,obj)
    for t in b.GetTracks():
        c = t.GetClass()
        if c == 'PCB_TRACK':
            s, e = t.GetStart(), t.GetEnd()
            tracks.append((s.x / NM, s.y / NM, e.x / NM, e.y / NM,
                           t.GetNetname(), int(t.GetLayer()), t.GetWidth() / NM, t))
        elif c == 'PCB_VIA':
            p = t.GetPosition()
            vias.append((p.x / NM, p.y / NM, t.GetNetname(), t))
    for fp in b.Footprints():
        ref = fp.GetReference()
        for p in fp.Pads():
            pp = p.GetPosition()
            bb = p.GetBoundingBox()
            try:
                x0, y0 = bb.GetX(), bb.GetY()
                x1, y1 = x0 + bb.GetWidth(), y0 + bb.GetHeight()
            except Exception:
                x0, y0, x1, y1 = pp.x / NM - 0.3, pp.y / NM - 0.3, pp.x / NM + 0.3, pp.y / NM + 0.3
            ds = p.GetDrillSize()
            pads.append((ref, p.GetPadName(), p.GetNetname(), int(fp.GetLayer()),
                         pp.x / NM, pp.y / NM, x0 / NM, y0 / NM, x1 / NM, y1 / NM,
                         (ds.x, ds.y), p))
    print('tracks', len(tracks), 'vias', len(vias), 'pads', len(pads), flush=True)

    # ---- spatial indexes ----
    trg = Grid()
    for t in tracks:
        sx, sy, ex, ey, net, layer, w, _ = t
        m = w / 2 + 1.0
        trg.insert(t, min(sx, ex) - m, min(sy, ey) - m, max(sx, ex) + m, max(sy, ey) + m)
    trv = Grid()
    for v in vias:
        trv.insert(v, v[0] - 1.0, v[1] - 1.0, v[0] + 1.0, v[1] + 1.0)
    padg = Grid()
    for p in pads:
        padg.insert(p, p[6] - 0.5, p[7] - 0.5, p[8] + 0.5, p[9] + 0.5)

    # ---- target set: SMD GND/+3V3 pads without stub-to-via ----
    def has_stub_to_via(px, py, net, layer):
        for t in trg.query(px - 1.6, py - 1.6, px + 1.6, py + 1.6):
            sx, sy, ex, ey, tnet, tlayer, w, _ = t
            if tnet != net or tlayer != layer:
                continue
            # No length bound: a same-net track running from the pad center to a
            # via means this pad is ALREADY tied to a plane via. Stage-3 stubs
            # reach up to ~3.4 mm (DISTS max); bounding at 1.5 mm re-targeted
            # those connected pads and added redundant vias.
            # one end at pad center?
            if math.hypot(sx - px, sy - py) < 0.05:
                ox, oy = ex, ey
            elif math.hypot(ex - px, ey - py) < 0.05:
                ox, oy = sx, sy
            else:
                continue
            # other end at a via?
            for v in trv.query(ox - 0.2, oy - 0.2, ox + 0.2, oy + 0.2):
                if v[2] == net and math.hypot(v[0] - ox, v[1] - oy) < 0.15:
                    return True
        return False

    targets = []
    for p in pads:
        ref, pin, net, layer, px, py, x0, y0, x1, y1, drill, _ = p
        if net not in ('GND', '+3V3'):
            continue
        if drill != (0, 0):
            continue  # THT: barrel reaches planes
        if has_stub_to_via(px, py, net, layer):
            continue
        targets.append(p)
    print('target pads (SMD GND/+3V3 without stub-to-via):', len(targets), flush=True)

    # ---- place stubs ----
    added_tracks = []
    added_vias = []
    results = []
    n_ok = n_fail = 0
    for p in targets:
        ref, pin, net, layer, px, py, x0, y0, x1, y1, drill, _ = p
        placed = None
        fail_reason = None
        for dist in DISTS:
            for dx, dy in DIRS:
                vx, vy = px + dx * dist, py + dy * dist
                # via constraints
                if keepout_hit(vx, vy, VIA_R + CLR + MARGIN):
                    fail_reason = fail_reason or 'keepout'
                    continue
                if not outline_ok(vx, vy, VIA_R + CLR + MARGIN):
                    fail_reason = fail_reason or 'outline'
                    continue
                # inside any pad bbox? via copper must not overlap pad copper;
                # same-net pad: annular ring may touch edge but not enter (no via-in-pad);
                # other-net: annular ring + 0.2 clearance. Margins scale with via size.
                bad_pad = False
                for q in padg.query(vx - 1.6, vy - 1.6, vx + 1.6, vy + 1.6):
                    qnet = q[2]
                    m_q = VIA_R if qnet == net else VIA_R + CLR
                    qx0, qy0, qx1, qy1 = q[6], q[7], q[8], q[9]
                    if (qx0 - m_q) <= vx <= (qx1 + m_q) and (qy0 - m_q) <= vy <= (qy1 + m_q):
                        bad_pad = True
                        break
                if bad_pad:
                    fail_reason = fail_reason or 'pad-bbox'
                    continue
                # via clearance to existing vias
                bad_via = False
                for v in trv.query(vx - 1.0, vy - 1.0, vx + 1.0, vy + 1.0):
                    if math.hypot(v[0] - vx, v[1] - vy) < 2 * VIA_R + CLR:
                        bad_via = True
                        break
                for v in added_vias:
                    if math.hypot(v[0] - vx, v[1] - vy) < 2 * VIA_R + CLR:
                        bad_via = True
                        break
                if bad_via:
                    fail_reason = fail_reason or 'via-clr'
                    continue
                # via clearance to track centerlines (worst case 0.5 wide)
                bad_trk = False
                for t in trg.query(vx - 1.0, vy - 1.0, vx + 1.0, vy + 1.0):
                    sx, sy, ex, ey, tnet, tlayer, w, _ = t
                    if tnet != net and seg_point_dist(vx, vy, sx, sy, ex, ey) < w / 2 + VIA_R + CLR:
                        bad_trk = True
                        break
                for t in added_tracks:
                    sx, sy, ex, ey = t[0], t[1], t[2], t[3]
                    if seg_point_dist(vx, vy, sx, sy, ex, ey) < STUB_W / 2 + VIA_R + CLR:
                        bad_trk = True
                        break
                if bad_trk:
                    fail_reason = fail_reason or 'track-clr'
                    continue
                # stub track samples
                ns = max(2, int(dist / 0.15))
                bad_stub = False
                for i in range(ns + 1):
                    f = i / ns
                    sxp = px + (vx - px) * f
                    syp = py + (vy - py) * f
                    if keepout_hit(sxp, syp, STUB_W / 2 + MARGIN):
                        bad_stub = True
                        break
                    if not outline_ok(sxp, syp, STUB_W / 2 + CLR):
                        bad_stub = True
                        break
                    # other pads: stub copper must keep 0.2 clearance from other-net
                    # pads (centerline >= STUB_W/2+CLR outside bbox); same-net may cross
                    for q in padg.query(sxp - 0.9, syp - 0.9, sxp + 0.9, syp + 0.9):
                        qref, qpin, qnet = q[0], q[1], q[2]
                        qx0, qy0, qx1, qy1 = q[6], q[7], q[8], q[9]
                        if qnet != net and q[3] == layer:
                            m_q = STUB_W / 2 + CLR
                            if (qx0 - m_q) <= sxp <= (qx1 + m_q) and (qy0 - m_q) <= syp <= (qy1 + m_q):
                                bad_stub = True
                                break
                    if bad_stub:
                        break
                    # tracks
                    for t in trg.query(sxp - 0.8, syp - 0.8, sxp + 0.8, syp + 0.8):
                        tsx, tsy, tex, tey, tnet, tlayer, w, _ = t
                        if tnet != net and tlayer == layer and seg_point_dist(sxp, syp, tsx, tsy, tex, tey) < STUB_W / 2 + w / 2 + CLR:
                            bad_stub = True
                            break
                    if bad_stub:
                        break
                    for t in added_tracks:
                        tsx, tsy, tex, tey = t[0], t[1], t[2], t[3]
                        if seg_point_dist(sxp, syp, tsx, tsy, tex, tey) < STUB_W + CLR:
                            bad_stub = True
                            break
                    if bad_stub:
                        break
                    # vias (exclude none; target via not yet added)
                    for v in trv.query(sxp - 0.8, syp - 0.8, sxp + 0.8, syp + 0.8):
                        if v[2] != net and math.hypot(v[0] - sxp, v[1] - syp) < VIA_R + STUB_W / 2 + CLR:
                            bad_stub = True
                            break
                    if bad_stub:
                        break
                if bad_stub:
                    fail_reason = fail_reason or 'stub-clr'
                    continue
                placed = (vx, vy)
                break
            if placed:
                break
        if placed:
            vx, vy = placed
            if not _dry:
                add_track(b, net, layer, (px, py), (vx, vy), STUB_W)
                add_via(b, net, (vx, vy), size=VIA_W, drill=DRILL)
            added_tracks.append((px, py, vx, vy))
            added_vias.append((vx, vy, net))
            # update indexes for subsequent pads
            trv.insert((vx, vy, net, None), vx - 1, vy - 1, vx + 1, vy + 1)
            trg.insert((px, py, vx, vy, net, layer, STUB_W, None),
                       min(px, vx) - 0.5, min(py, vy) - 0.5, max(px, vx) + 0.5, max(py, vy) + 0.5)
            n_ok += 1
            results.append({'ref': ref, 'pin': pin, 'net': net, 'layer': 'F.Cu' if layer == 0 else 'B.Cu',
                            'pad': [round(px, 3), round(py, 3)], 'via': [round(vx, 3), round(vy, 3)],
                            'stub_len': round(math.hypot(vx - px, vy - py), 3), 'status': 'ok'})
            print(f'  OK {ref}.{pin} [{net}] L{layer} via=({vx:.3f},{vy:.3f}) stub={math.hypot(vx-px,vy-py):.2f}mm', flush=True)
        else:
            n_fail += 1
            results.append({'ref': ref, 'pin': pin, 'net': net, 'layer': 'F.Cu' if layer == 0 else 'B.Cu',
                            'pad': [round(px, 3), round(py, 3)], 'status': 'FAIL', 'reason': fail_reason})
            print(f'  FAIL {ref}.{pin} [{net}] L{layer} pad=({px:.3f},{py:.3f}) reason={fail_reason}', flush=True)

    print(f'placed {n_ok}, failed {n_fail}', flush=True)
    if not _dry:
        ok = pcbnew.SaveBoard(_out, b)
        print('saved', _out, ok, os.path.getsize(_out) if os.path.exists(_out) else -1, flush=True)
    json.dump({'via': [VIA_W, DRILL], 'dry': _dry, 'placed': n_ok, 'failed': n_fail, 'results': results},
              open(_res, 'w'), indent=1)
    print('results ->', _res, flush=True)


if __name__ == '__main__':
    main()
