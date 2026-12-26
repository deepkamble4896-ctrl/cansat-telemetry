"""Diag 5: enumerate all 12 zone blocks from raw file; trace connections around
(24.55,47.0) and (26.45,47.0); verify plane fill covers dangling vias;
build minimal test board to pin down via_dangling semantics."""
import sys, json, re, collections, subprocess, os
sys.path.insert(0, 'tools/stage2')
import pcbnew

NM = 1_000_000
txt = open('full/cansat.kicad_pcb', encoding='utf-8').read()

print('=== all zone blocks in file ===')
positions = [m.start() for m in re.finditer(r'\(zone\b', txt)]
for zs in positions:
    depth = 0; j = zs
    while j < len(txt):
        if txt[j] == '(':
            depth += 1
        elif txt[j] == ')':
            depth -= 1
            if depth == 0:
                break
        j += 1
    blk = txt[zs:j+1]
    name = re.search(r'\(name "([^"]*)"\)', blk)
    net = re.search(r'\(net "([^"]*)"\)', blk)
    layers = re.findall(r'\(layer "([^"]+)"\)', blk)
    pts = re.findall(r'\(xy ([\d.\-]+) ([\d.\-]+)\)', blk)
    xs = [float(p[0]) for p in pts]; ys = [float(p[1]) for p in pts]
    bbox = (min(xs), min(ys), max(xs), max(ys)) if pts else None
    ko = '(keepout' in blk
    filled = 'filled_polygon' in blk
    print(f'zone name={name.group(1) if name else "?"} net={net.group(1) if net else "?"} '
          f'layers={sorted(set(layers))} bbox={bbox} keepout={ko} filled={filled} pts={len(pts)}')

print('=== track endpoints near (24.55,47.0) and (26.45,47.0) ===')
b = pcbnew.LoadBoard('full/cansat.kicad_pcb')
for (tx, ty) in [(24.55, 47.0), (26.45, 47.0)]:
    print(f'--- near ({tx},{ty}) ---')
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            continue
        for tag, p in [('S', t.GetStart()), ('E', t.GetEnd())]:
            if abs(p.x/NM - tx) < 0.3 and abs(p.y/NM - ty) < 0.3:
                print(f'  {t.GetNetname()} {tag} ({p.x/NM:.3f},{p.y/NM:.3f}) -> '
                      f'({t.GetStart().x/NM:.3f},{t.GetStart().y/NM:.3f})-({t.GetEnd().x/NM:.3f},{t.GetEnd().y/NM:.3f}) w={t.GetWidth()/NM}')
    for t in b.GetTracks():
        if t.GetClass() != 'PCB_VIA':
            continue
        p = t.GetPosition()
        if abs(p.x/NM - tx) < 0.3 and abs(p.y/NM - ty) < 0.3:
            print(f'  VIA {t.GetNetname()} ({p.x/NM:.3f},{p.y/NM:.3f})')
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            pp = pad.GetPosition()
            if abs(pp.x/NM - tx) < 0.5 and abs(pp.y/NM - ty) < 0.5:
                print(f'  PAD {fp.GetReference()}.{pad.GetNumber()} [{pad.GetNetname()}] ({pp.x/NM:.3f},{pp.y/NM:.3f})')

print('=== tracks touching J401 pads 4,6,9 and SH pads ===')
j401_targets = [(24.55, 41.394, 'pad4+3V3'), (22.35, 41.394, 'pad6GND'), (19.2, 41.394, 'pad9GND'),
                (18.25, 45.694, 'SH1'), (18.25, 56.044, 'SH2'), (29.4, 41.394, 'SH3'), (31.75, 56.494, 'SH4')]
for (px, py, tag) in j401_targets:
    hits = []
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            continue
        for p in (t.GetStart(), t.GetEnd()):
            if abs(p.x/NM - px) < 0.05 and abs(p.y/NM - py) < 0.05:
                hits.append(f'{t.GetNetname()} ({t.GetStart().x/NM:.2f},{t.GetStart().y/NM:.2f})->({t.GetEnd().x/NM:.2f},{t.GetEnd().y/NM:.2f})')
    for t in b.GetTracks():
        if t.GetClass() != 'PCB_VIA':
            continue
        p = t.GetPosition()
        if abs(p.x/NM - px) < 0.05 and abs(p.y/NM - py) < 0.05:
            hits.append(f'VIA[{t.GetNetname()}]')
    print(f'{tag} ({px},{py}):', hits if hits else 'NOTHING')

print('=== does GND_In1 fill cover dangling vias? ===')
# parse GND_In1 filled polygon points
i = txt.find('"GND_In1"')
zs = txt.rfind('(zone', 0, i)
depth = 0; j = zs
while j < len(txt):
    if txt[j] == '(':
        depth += 1
    elif txt[j] == ')':
        depth -= 1
        if depth == 0:
            break
    j += 1
blk = txt[zs:j+1]
fp_start = blk.find('(filled_polygon')
fp_blk = blk[fp_start:]
pts = [(float(a), float(bb)) for a, bb in re.findall(r'\(xy ([\d.\-]+) ([\d.\-]+)\)', fp_blk)]
print('fill contour points:', len(pts))
def inside_poly(x, y, poly):
    n = len(poly); inside = False
    j2 = n - 1
    for i2 in range(n):
        xi, yi = poly[i2]; xj, yj = poly[j2]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j2 = i2
    return inside
d = json.load(open('generated/pcb/drc_4l_baseline.json'))
dang = [v for v in d['violations'] if v['type'] == 'via_dangling']
cnt = 0
for v in dang[:10]:
    it = v['items'][0]
    x, y = it['pos']['x'], it['pos']['y']
    print(f'  via ({x},{y}) inside fill contour: {inside_poly(x, y, pts)}')
