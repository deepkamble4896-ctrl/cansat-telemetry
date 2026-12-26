"""Diag 2: raw violation details, via layer-set census, dangling-via connectivity,
what copper the partial step-3 added (tracks by net vs backup), dru file."""
import sys, json, collections
sys.path.insert(0, 'tools/stage2')
import pcbnew

NM = 1_000_000
d = json.load(open('generated/pcb/drc_4l_baseline.json'))
print('=== RAW items_not_allowed + clearance ===')
for v in d['violations']:
    if v['type'] in ('items_not_allowed', 'clearance'):
        print(json.dumps(v, indent=1)[:900])
        print('---')

print('=== via layer-set census (current board) ===')
b = pcbnew.LoadBoard('full/cansat.kicad_pcb')
pat = collections.Counter()
pat_net = collections.Counter()
for t in b.GetTracks():
    if t.GetClass() != 'PCB_VIA':
        continue
    ls = t.GetLayerSet()
    key = ''.join(['F' if ls.Contains(pcbnew.F_Cu) else '-',
                   '1' if ls.Contains(pcbnew.In1_Cu) else '-',
                   '2' if ls.Contains(pcbnew.In2_Cu) else '-',
                   'B' if ls.Contains(pcbnew.B_Cu) else '-'])
    pat[key] += 1
    pat_net[(key, t.GetNetname())] += 1
print('patterns:', dict(pat))
print('by net:', dict(pat_net))

print('=== tracks by net (current vs planes backup) ===')
def track_nets(path):
    bb = pcbnew.LoadBoard(path)
    c = collections.Counter()
    for t in bb.GetTracks():
        if t.GetClass() != 'PCB_VIA':
            c[t.GetNetname()] += 1
    return c
cur = track_nets('full/cansat.kicad_pcb')
bak = track_nets('full/cansat_pre4layer_planes.kicad_pcb')
diff = {k: cur[k] - bak.get(k, 0) for k in cur if cur[k] != bak.get(k, 0)}
print('track count changes by net:', diff)

print('=== dangling check: refill + connectivity of grid vias ===')
from pcbnew import ZONE_FILLER
b.BuildConnectivity()
ZONE_FILLER(b).Fill(b.Zones(), True)
b.GetConnectivity().RecalculateRatsnest()
tested = 0
for t in b.GetTracks():
    if t.GetClass() != 'PCB_VIA' or t.GetNetname() != 'GND':
        continue
    pos = t.GetPosition()
    x, y = pos.x / NM, pos.y / NM
    if abs(x - round(x)) < 1e-6 and abs(y - round(y)) < 1e-6 and (round(x) % 3 == 0) and (round(y) % 3 == 0):
        items = b.GetConnectivity().GetConnectedItems(t)
        ls = t.GetLayerSet()
        print(f'via ({x},{y}) layers F={ls.Contains(pcbnew.F_Cu)} In1={ls.Contains(pcbnew.In1_Cu)} In2={ls.Contains(pcbnew.In2_Cu)} B={ls.Contains(pcbnew.B_Cu)} conns={len(items)}')
        for i in items[:8]:
            cls = i.GetClass()
            extra = ''
            if cls == 'PCB_TRACK':
                extra = f' net={i.GetNetname()} layer={pcbnew.GetLayerName(i.GetLayer())}'
            elif cls == 'PAD':
                extra = f' fp={i.GetFootprint().GetReference()} net={i.GetNetname()}'
            print('   ->', cls, extra)
        tested += 1
        if tested >= 4:
            break

print('=== zone fill state in saved file ===')
txt = open('full/cansat.kicad_pcb', encoding='utf-8').read()
import re
for m in re.finditer(r'\(zone \(layer "([^"]+)"\)[^{]*?\(net "([^"]*)"\)', txt):
    pass
# simpler: find zone blocks and whether filled_polygon appears inside
for name in ['GND_In1', 'P3V3_In2', 'screw_head_keepout_H1']:
    i = txt.find(f'"{name}"')
    if i >= 0:
        seg = txt[i:i+4000]
        print(name, 'has filled_polygon:', 'filled_polygon' in seg, '| seg head:', seg[:120].replace('\n', ' '))
print('total filled_polygon lines:', txt.count('filled_polygon'))
