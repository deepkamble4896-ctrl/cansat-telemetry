"""Diagnose the 4-layer board state: copper census vs backup, zones/fill,
the 5 copper violations, and why stitching vias report via_dangling."""
import sys, json, math
sys.path.insert(0, 'tools/stage2')
import pcbnew

NM = 1_000_000

def lset_names(ls):
    out = []
    for name, lid in [('F.Cu', pcbnew.F_Cu), ('In1.Cu', pcbnew.In1_Cu),
                      ('In2.Cu', pcbnew.In2_Cu), ('B.Cu', pcbnew.B_Cu)]:
        if ls.Contains(lid):
            out.append(name)
    return out

def census(path):
    b = pcbnew.LoadBoard(path)
    tr = [t for t in b.GetTracks() if t.GetClass() != 'PCB_VIA']
    vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
    layers = {}
    for t in tr:
        layers[int(t.GetLayer())] = layers.get(int(t.GetLayer()), 0) + 1
    vnets = {}
    for v in vias:
        vnets[v.GetNetname()] = vnets.get(v.GetNetname(), 0) + 1
    zones = []
    for z in b.Zones():
        zones.append({
            'name': z.GetZoneName(), 'net': z.GetNetname(),
            'layers': lset_names(z.GetLayerSet()),
        })
    return {
        'tracks': len(tr), 'track_layers': layers, 'vias': len(vias),
        'via_nets': vnets, 'zones': zones,
        'copper_layers': b.GetCopperLayerCount(),
    }

print('=== CURRENT ===')
cur = census('full/cansat.kicad_pcb')
print(json.dumps(cur, indent=1))
print('=== PLANES BACKUP (pre-plane, post-conversion) ===')
bak = census('full/cansat_pre4layer_planes.kicad_pcb')
print(json.dumps({'tracks': bak['tracks'], 'vias': bak['vias'], 'copper_layers': bak['copper_layers']}, indent=1))

# --- locate the violation items ---
b = pcbnew.LoadBoard('full/cansat.kicad_pcb')

print('=== keepout vias: what rule area contains them? ===')
pts = [(18.705025, 41.889075, 'GND'), (25.044975, 47.494975, 'GND'), (27.15, 47.0, '+3V3')]
for z in b.Zones():
    name = z.GetZoneName()
    poly = z.Outline()
    print('zone:', name, 'net', z.GetNetname(), 'layers', lset_names(z.GetLayerSet()))
    for (x, y, net) in pts:
        v = pcbnew.VECTOR2I(int(x*NM), int(y*NM))
        try:
            inside = poly.HitTest(v)
        except Exception as ex:
            inside = 'err:' + str(ex)
        print(f'  hit({x},{y},{net}):', inside)

print('=== clearance violations: find the 2.5mm GND track on F.Cu ===')
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        continue
    if t.GetNetname() == 'GND' and int(t.GetLayer()) == int(pcbnew.F_Cu):
        L = t.GetLength() / NM
        if abs(L - 2.5) < 0.05:
            s, e = t.GetStart(), t.GetEnd()
            print('GND 2.5mm track F.Cu:', (s.x/NM, s.y/NM), '->', (e.x/NM, e.y/NM), 'width', t.GetWidth()/NM)

print('=== U501 pad 8 ===')
for fp in b.GetFootprints():
    if fp.GetReference() == 'U501':
        for p in fp.Pads():
            if p.GetNumber() == '8':
                pos = p.GetPosition()
                print('U501.8 net', p.GetNetname(), 'at', (pos.x/NM, pos.y/NM))

print('=== what is at (13.61, 8.49) and (14.26, 8.49)? ===')
for fp in b.GetFootprints():
    pos = fp.GetPosition()
    if abs(pos.x/NM - 14) < 3 and abs(pos.y/NM - 8.5) < 3:
        print('footprint near:', fp.GetReference(), fp.GetFieldValue('Value'), (pos.x/NM, pos.y/NM))

print('=== dangling via check: connectivity after refill ===')
from pcbnew import ZONE_FILLER
b.BuildConnectivity()
filler = ZONE_FILLER(b)
filler.Fill(b.Zones(), True)
b.GetConnectivity().RecalculateRatsnest()
tested = 0
for t in b.GetTracks():
    if t.GetClass() != 'PCB_VIA':
        continue
    pos = t.GetPosition()
    x, y = pos.x/NM, pos.y/NM
    if (round(x), round(y)) in [(18, 3), (15, 54), (33, 33)]:
        items = b.GetConnectivity().GetConnectedItems(t)
        ls = t.GetLayerSet()
        print(f'via {t.GetNetname()} at ({x},{y}) layers F={ls.Contains(pcbnew.F_Cu)} In1={ls.Contains(pcbnew.In1_Cu)} In2={ls.Contains(pcbnew.In2_Cu)} B={ls.Contains(pcbnew.B.Cu)} connected_items={len(items)}')
        for i in items[:6]:
            print('   ->', i.GetClass())
        tested += 1
        if tested >= 3:
            break
