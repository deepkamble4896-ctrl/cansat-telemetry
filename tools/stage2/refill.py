import sys
sys.path.insert(0, 'tools/stage2')
from helpers import *
B = 'full/cansat.kicad_pcb'
b = load(B)
filler = pcbnew.ZONE_FILLER(b)
zones = [z for z in b.Zones() if not z.GetIsRuleArea()]
ok = filler.Fill(zones)
print("filled", len(zones), "zones ok=", ok)
for z in zones:
    print(" ", z.GetZoneName(), b.GetLayerName(z.GetLayer()), "area mm2:", round(z.GetFilledArea() / 1e12, 1))
save(b, B)
