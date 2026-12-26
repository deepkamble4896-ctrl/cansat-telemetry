import sys
sys.path.insert(0, 'tools/stage2')
from helpers import *

B = 'full/cansat.kicad_pcb'
b = load(B)
OCT = [(0,17),(0,41),(17,58),(41,58),(58,41),(58,17),(41,0),(17,0)]
gnd = b.FindNet('GND')
assert gnd is not None

for z in list(b.Zones()):
    if not z.GetIsRuleArea():
        b.Remove(z)

def add_zone(layer, clearance, name, tgap, tspoke):
    z = pcbnew.ZONE(b)
    z.SetLayer(layer)
    z.SetNet(gnd)
    z.SetIsRuleArea(False)
    z.SetZoneName(name)
    z.SetAssignedPriority(0)
    z.SetLocalClearance(pcbnew.FromMM(clearance))
    z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if CONN == 'full' else pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(pcbnew.FromMM(tgap))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(tspoke))
    z.SetIsFilled(False)
    o = z.Outline()
    o.NewOutline()
    for x, y in OCT:
        o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    b.Add(z)
    print("added zone", name, "clearance", clearance, "tgap", tgap, "tspoke", tspoke)

T = float(sys.argv[1]) if len(sys.argv) > 1 else 0.20
S = float(sys.argv[2]) if len(sys.argv) > 2 else 0.30
CF = float(sys.argv[3]) if len(sys.argv) > 3 else 0.25
CB = float(sys.argv[4]) if len(sys.argv) > 4 else 0.20
CONN = sys.argv[5] if len(sys.argv) > 5 else 'full'
add_zone(pcbnew.F_Cu, CF, "GND_F", T, S)
add_zone(pcbnew.B_Cu, CB, "GND_B", T, S)
save(b, B)
print("zones saved")
