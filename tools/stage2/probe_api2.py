"""API probe 2: LSET methods, list constructor, Contains calibration, via create."""
import sys
sys.path.insert(0, 'tools/stage2')
import pcbnew

NM = 1_000_000
b = pcbnew.LoadBoard('full/cansat.kicad_pcb')

print('LSET methods:', [m for m in dir(pcbnew.LSET) if not m.startswith('_')])

# known FB via at (40.2, 14.15)
target = None
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        p = t.GetPosition()
        if abs(p.x/NM - 40.2) < 0.01 and abs(p.y/NM - 14.15) < 0.01:
            target = t
            break
print('found via at 40.2,14.15:', target is not None)
if target:
    ls = target.GetLayerSet()
    print('its layers via Contains:', {n: ls.Contains(getattr(pcbnew, n)) for n in ('F_Cu', 'In1_Cu', 'In2_Cu', 'B_Cu')})
    # other membership-ish methods
    for m in ('Test', 'Member', 'Contains'):
        if hasattr(ls, m):
            try:
                print(f'  {m}(In1_Cu):', getattr(ls, m)(pcbnew.In1_Cu))
            except Exception as e:
                print(f'  {m} fail:', e)

# list-form LSET
try:
    ls4 = pcbnew.LSET([pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu])
    print('LSET(list) ok')
    print('  Contains F:', ls4.Contains(pcbnew.F_Cu), 'In1:', ls4.Contains(pcbnew.In1_Cu),
          'In2:', ls4.Contains(pcbnew.In2_Cu), 'B:', ls4.Contains(pcbnew.B_Cu))
    ls1 = pcbnew.LSET([pcbnew.F_Cu])
    print('  ls1 Contains F:', ls1.Contains(pcbnew.F_Cu), 'In1:', ls1.Contains(pcbnew.In1_Cu))
except Exception as e:
    print('LSET(list) fail:', e)

# via create with list-form LSET
try:
    nv = pcbnew.PCB_VIA(b)
    nv.SetPosition(pcbnew.VECTOR2I(20 * NM, 20 * NM))
    nv.SetWidth(int(0.6 * NM))
    nv.SetDrill(int(0.3 * NM))
    nv.SetLayerSet(pcbnew.LSET([pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]))
    nets = b.GetNetsByName()
    nv.SetNet(nets['GND'])
    b.Add(nv)
    print('via added OK; net:', nv.GetNetname())
    ls2 = nv.GetLayerSet()
    print('  new via Contains:', {n: ls2.Contains(getattr(pcbnew, n)) for n in ('F_Cu', 'In1_Cu', 'In2_Cu', 'B_Cu')})
    b.Remove(nv)
    print('  removed')
except Exception as e:
    print('via create fail:', e)

print('NOT SAVED')
