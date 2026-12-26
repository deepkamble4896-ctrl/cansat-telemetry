import sys
sys.path.insert(0, 'tools/stage2')
from helpers import *

B = 'full/cansat.kicad_pcb'
b = load(B)
F = pcbnew.F_Cu
# 50 ohm grounded CPWG, F.Cu, no vias. w=1.70 mm, gap=0.30 mm (top GND zone clearance),
# Er=4.3 assumed, h=1.6 mm FR4, 1 oz Cu. Narrowed to 0.90 mm at every pad.
# LORA_ANT_MOD: U301.21 -> C304.1 -> R302.1
add_track(b, 'LORA_ANT_MOD', F, (45.10, 22.07), (46.80, 22.07), 0.90)
add_track(b, 'LORA_ANT_MOD', F, (46.80, 22.07), (48.30, 22.07), 1.70)
add_track(b, 'LORA_ANT_MOD', F, (48.30, 22.07), (48.875, 22.07), 0.90)
# LORA_ANT: R302.2 -> C305.1 -> J301.1
add_track(b, 'LORA_ANT', F, (50.525, 22.07), (51.10, 22.07), 0.90)
add_track(b, 'LORA_ANT', F, (51.10, 22.07), (53.20, 22.07), 1.70)
add_track(b, 'LORA_ANT', F, (53.20, 22.07), (54.165, 22.07), 0.90)
save(b, B)
print("step1 RF tracks added")
