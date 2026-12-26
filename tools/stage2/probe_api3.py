"""API probe 3: Seq() verification, SetLayerSet mutation, new-via creation,
pad layer + pad extent APIs. In-memory only."""
import sys
sys.path.insert(0, 'tools/stage2')
import pcbnew

NM = 1_000_000
b = pcbnew.LoadBoard('full/cansat.kicad_pcb')

def lset_of(layers):
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    return ls

LNAME = {0: 'F.Cu', 1: 'In1.Cu', 2: 'In2.Cu', 31: 'B.Cu'}

def seq_str(ls):
    try:
        return [LNAME.get(int(l), str(l)) for l in ls.Seq()]
    except Exception as e:
        return f'Seq fail: {e}'

L4 = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
L2 = [pcbnew.F_Cu, pcbnew.B_Cu]

# 1. FB via at (40.2, 14.15)
via = None
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        p = t.GetPosition()
        if abs(p.x/NM - 40.2) < 0.01 and abs(p.y/NM - 14.15) < 0.01:
            via = t
            break
print('via found:', via is not None)
print('seq before:', seq_str(via.GetLayerSet()))

# 2. mutate to 4-layer and back
via.SetLayerSet(lset_of(L4))
print('seq after 4L:', seq_str(via.GetLayerSet()))
via.SetLayerSet(lset_of(L2))
print('seq after revert:', seq_str(via.GetLayerSet()))

# 3. new via
nv = pcbnew.PCB_VIA(b)
nv.SetPosition(pcbnew.VECTOR2I(20 * NM, 20 * NM))
nv.SetWidth(int(0.6 * NM))
nv.SetDrill(int(0.3 * NM))
nv.SetLayerSet(lset_of(L4))
nv.SetNet(b.GetNetsByName()['GND'])
b.Add(nv)
print('new via seq:', seq_str(nv.GetLayerSet()), 'net:', nv.GetNetname())
b.Remove(nv)
print('new via removed')

# 4. pad layers
print('=== pad layer API ===')
targets = {'J1': ['B1'], 'U501': ['8'], 'C4': ['2'], 'TP6': ['1'], 'J401': ['6', 'SH'], 'Q1': ['6']}
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if ref in targets:
        for p in fp.Pads():
            if p.GetNumber() in targets[ref]:
                try:
                    lay = p.GetLayer()
                    ln = LNAME.get(int(lay), str(lay))
                except Exception as e:
                    ln = f'err {e}'
                # extent methods
                ext = [m for m in dir(p) if 'ound' in m or 'xtent' in m or 'olygon' in m]
                print(f'{ref}.{p.GetNumber()} net={p.GetNetname()} layer={ln} extent_methods={ext[:6]}')

print('NOT SAVED')
