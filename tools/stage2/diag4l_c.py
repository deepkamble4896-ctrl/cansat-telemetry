"""Diag 3: provenance of bad copper, J401 keepout source, U501/J401 pad maps,
exact unconnected pad list for GND/+3V3, dangling-via provenance."""
import sys, json, collections, re
sys.path.insert(0, 'tools/stage2')
import pcbnew

NM = 1_000_000
b = pcbnew.LoadBoard('full/cansat.kicad_pcb')
bak = pcbnew.LoadBoard('full/cansat_pre4layer_planes.kicad_pcb')

def via_keys(board):
    s = set()
    for t in board.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            p = t.GetPosition()
            s.add((round(p.x/NM, 4), round(p.y/NM, 4), t.GetNetname()))
    return s
cur_v, bak_v = via_keys(b), via_keys(bak)

print('=== provenance of the 3 keepout vias ===')
for (x, y, net) in [(18.705025, 41.889075, 'GND'), (25.044975, 47.494975, 'GND'), (27.15, 47.0, '+3V3')]:
    k = (round(x, 4), round(y, 4), net)
    print(k, 'in backup:', k in bak_v, '| in current:', k in cur_v)

print('=== is the 2.5mm GND track in backup? ===')
def tracks_near(board, x, y, net, rad=0.3):
    out = []
    for t in board.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            continue
        if t.GetNetname() != net:
            continue
        s, e = t.GetStart(), t.GetEnd()
        mx, my = (s.x+e.x)/2/NM, (s.y+e.y)/2/NM
        if abs(mx-x) < rad and abs(my-y) < rad:
            out.append((round(s.x/NM,3), round(s.y/NM,3), round(e.x/NM,3), round(e.y/NM,3), round(t.GetLength()/NM,3)))
    return out
print('current near (13.4,7.6) GND:', tracks_near(b, 13.4, 7.6, 'GND'))
print('backup near (13.4,7.6) GND:', tracks_near(bak, 13.4, 7.6, 'GND'))
print('current near (13.61,8.49) +3V3:', tracks_near(b, 13.61, 8.49, '+3V3', 0.5))
print('backup near (13.61,8.49) +3V3:', tracks_near(bak, 13.61, 8.49, '+3V3', 0.5))

print('=== keepout strings in board file ===')
txt = open('full/cansat.kicad_pcb', encoding='utf-8').read()
for m in re.finditer(r'(?i)keepout', txt):
    print(' ctx:', txt[max(0,m.start()-80):m.start()+80].replace('\n',' '))
    break
print('keepout occurrences:', len(re.findall(r'(?i)keepout', txt)))

print('=== J401 footprint block ===')
i = txt.find('"J401"')
blk = txt[i-200:i+3000]
# print layer/uuid/net + pad summary lines
print(blk[:1500].replace('\t', ' ')[:1500])

print('=== J401 pads ===')
for fp in b.GetFootprints():
    if fp.GetReference() == 'J401':
        print('J401 pos', (fp.GetPosition().x/NM, fp.GetPosition().y/NM), 'layers', fp.GetLayer())
        for p in fp.Pads():
            pos = p.GetPosition()
            print(f'  pad {p.GetNumber()} net={p.GetNetname()} at ({pos.x/NM:.3f},{pos.y/NM:.3f}) shape={p.GetShape()}')

print('=== U501 pads ===')
for fp in b.GetFootprints():
    if fp.GetReference() == 'U501':
        print('U501 pos', (fp.GetPosition().x/NM, fp.GetPosition().y/NM))
        for p in fp.Pads():
            pos = p.GetPosition()
            print(f'  pad {p.GetNumber()} net={p.GetNetname()} at ({pos.x/NM:.3f},{pos.y/NM:.3f})')

print('=== unconnected GND/+3V3 pads from DRC ===')
d = json.load(open('generated/pcb/drc_4l_baseline.json'))
want = collections.defaultdict(list)
for u in d['unconnected_items']:
    for it in u['items']:
        desc = it['description']
        m = re.match(r'Pad (\S+) \[(.*?)\] of (\S+)', desc)
        if m:
            want[m.group(3) + '.' + m.group(1)].append(m.group(2))
gnd_pads = sorted(k for k, v in want.items() if 'GND' in v)
p3v3_pads = sorted(k for k, v in want.items() if '+3V3' in v)
print('unconnected GND pads (%d):' % len(gnd_pads), gnd_pads)
print('unconnected +3V3 pads (%d):' % len(p3v3_pads), p3v3_pads)

print('=== dangling vias all in backup? ===')
dang = [v for v in d['violations'] if v['type'] == 'via_dangling']
inbox = 0
for v in dang:
    it = v['items'][0]
    k = (round(it['pos']['x'],4), round(it['pos']['y'],4), 'GND')
    if k in bak_v:
        inbox += 1
print(f'{inbox}/{len(dang)} dangling vias exist in pre-plane backup')
