"""API probe: create/remove track+via, SetLayerSet forms, net lookup. In-memory only."""
import sys
sys.path.insert(0, 'tools/stage2')
import pcbnew

NM = 1_000_000
b = pcbnew.LoadBoard('full/cansat.kicad_pcb')
print('loaded')

# nets
try:
    nets = b.GetNetsByName()
    gnd = nets['GND']
    print('net GND ok:', gnd.GetNetname(), gnd.GetNetCode())
except Exception as e:
    print('net lookup fail:', e)
    gnd = None

# via layer ops
via = None
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        via = t
        break
print('via type:', via.GetClass())
ls = via.GetLayerSet()
print('via layer set contains:', {n: ls.Contains(getattr(pcbnew, n)) for n in ('F_Cu', 'In1_Cu', 'In2_Cu', 'B_Cu')})

# LSET construction forms
for form in ('LSET()', 'from_flags', 'Enable'):
    try:
        if form == 'LSET()':
            t_ls = pcbnew.LSET()
            print('LSET() ok:', t_ls)
        elif form == 'from_flags':
            t_ls = pcbnew.LSET(pcbnew.F_Cu)
            print('LSET(F_Cu) ok')
        else:
            t_ls = pcbnew.LSET()
            t_ls.Enable(pcbnew.F_Cu)
            t_ls.Enable(pcbnew.In1_Cu)
            print('Enable ok, contains In1:', t_ls.Contains(pcbnew.In1_Cu))
    except Exception as e:
        print(form, 'fail:', e)

# try setting a 4-layer set on a copy? mutate via then revert
try:
    full = pcbnew.LSET()
    for n in ('F_Cu', 'In1_Cu', 'In2_Cu', 'B_Cu'):
        full.Enable(getattr(pcbnew, n))
    via.SetLayerSet(full)
    ls2 = via.GetLayerSet()
    print('after SetLayerSet:', {n: ls2.Contains(getattr(pcbnew, n)) for n in ('F_Cu', 'In1_Cu', 'In2_Cu', 'B_Cu')})
    # revert
    two = pcbnew.LSET()
    two.Enable(pcbnew.F_Cu)
    two.Enable(pcbnew.B_Cu)
    via.SetLayerSet(two)
    print('reverted')
except Exception as e:
    print('SetLayerSet fail:', e)

# create track
try:
    nt = pcbnew.PCB_TRACK(b)
    nt.SetStart(pcbnew.VECTOR2I(10 * NM, 10 * NM))
    nt.SetEnd(pcbnew.VECTOR2I(11 * NM, 10 * NM))
    nt.SetWidth(int(0.2 * NM))
    nt.SetLayer(pcbnew.F_Cu)
    if gnd:
        nt.SetNet(gnd)
    b.Add(nt)
    print('track added, tracks now:', sum(1 for _ in b.GetTracks()))
    b.Remove(nt)
    print('track removed')
except Exception as e:
    print('track create fail:', e)

# create via
try:
    nv = pcbnew.PCB_VIA(b)
    nv.SetPosition(pcbnew.VECTOR2I(20 * NM, 20 * NM))
    nv.SetWidth(int(0.6 * NM))
    nv.SetDrill(int(0.3 * NM))
    full2 = pcbnew.LSET()
    for n in ('F_Cu', 'In1_Cu', 'In2_Cu', 'B_Cu'):
        full2.Enable(getattr(pcbnew, n))
    nv.SetLayerSet(full2)
    if gnd:
        nv.SetNet(gnd)
    b.Add(nv)
    print('via added')
    ls3 = nv.GetLayerSet()
    print('new via layers:', {n: ls3.Contains(getattr(pcbnew, n)) for n in ('F_Cu', 'In1_Cu', 'In2_Cu', 'B_Cu')})
    b.Remove(nv)
    print('via removed')
except Exception as e:
    print('via create fail:', e)

print('final track count:', sum(1 for _ in b.GetTracks()))
print('NOT SAVED — probe only')
