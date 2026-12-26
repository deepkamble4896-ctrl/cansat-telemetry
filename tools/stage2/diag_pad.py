"""Diagnose why a target pad cannot get a via: print pad bbox, nearby pad/track
geometry, and per-candidate blocking constraint with the gap distance."""
import sys, math
sys.path.insert(0, 'tools/stage2')
import pcbnew

NM = 1_000_000
b = pcbnew.LoadBoard('generated/pcb/step3_pass1c.kicad_pcb')

TARGET_REF, TARGET_PIN = 'C21', '1'

pads = []
for fp in b.Footprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        pp = p.GetPosition()
        bb = p.GetBoundingBox()
        x0, y0 = bb.GetX() / NM, bb.GetY() / NM
        x1, y1 = x0 + bb.GetWidth() / NM, y0 + bb.GetHeight() / NM
        pads.append({'ref': ref, 'pin': p.GetPadName(), 'net': p.GetNetname(),
                     'x': pp.x / NM, 'y': pp.y / NM, 'bbox': (x0, y0, x1, y1)})

tgt = next(p for p in pads if p['ref'] == TARGET_REF and p['pin'] == TARGET_PIN)
print('TARGET', TARGET_REF + '.' + TARGET_PIN, 'net', tgt['net'], 'pos', tgt['x'], tgt['y'], 'bbox', [round(v, 3) for v in tgt['bbox']])

# nearby pads within 4mm
print('\nNearby pads (within 4mm of target center):')
for p in pads:
    if p is tgt:
        continue
    d = math.hypot(p['x'] - tgt['x'], p['y'] - tgt['y'])
    if d < 4.0:
        bb = p['bbox']
        print(f"  {p['ref']}.{p['pin']:>3} [{p['net']:>6}] center=({p['x']:.3f},{p['y']:.3f}) d={d:.2f} bbox=[{bb[0]:.2f},{bb[1]:.2f},{bb[2]:.2f},{bb[3]:.2f}] size={bb[2]-bb[0]:.2f}x{bb[3]-bb[1]:.2f}")

# for a few candidate directions/distances, compute distance to nearest other-net pad copper
print('\nCandidate analysis (distance from via center to nearest other-net pad bbox):')
DIRS = [(math.cos(math.radians(i * 30)), math.sin(math.radians(i * 30))) for i in range(12)]
for dist in [0.7, 1.2, 2.0, 3.0]:
    for dx, dy in DIRS[:6]:
        vx, vy = tgt['x'] + dx * dist, tgt['y'] + dy * dist
        # nearest other-net pad bbox edge distance
        best = 99
        worst_pad = None
        for p in pads:
            if p['net'] == tgt['net']:
                continue
            bb = p['bbox']
            # distance from point to rect
            cx = max(bb[0], min(vx, bb[2]))
            cy = max(bb[1], min(vy, bb[3]))
            d = math.hypot(vx - cx, vy - cy)
            if d < best:
                best = d
                worst_pad = p['ref'] + '.' + p['pin']
        # via needs center >= 0.5 from other-net pad copper (0.3 radius + 0.2 clr)
        status = 'OK' if best >= 0.5 else f'BLOCKED by {worst_pad} (d={best:.2f}<0.5)'
        print(f"  dist={dist} dir=({dx:.2f},{dy:.2f}) via=({vx:.2f},{vy:.2f}) nearest_othernet_pad_d={best:.2f} {status}")
