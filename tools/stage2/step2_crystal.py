import sys
sys.path.insert(0, 'tools/stage2')
from helpers import *
B = 'full/cansat.kicad_pcb'
b = load(B)
F = pcbnew.F_Cu
# Crystal Y1 (32.768 kHz) - short top-side tracks, 0.2 mm
# OSC32_IN: Y1.1 -> C29.1 -> U1.3
add_track(b, 'OSC32_IN', F, (11.55, 22.90), (10.30, 22.90), 0.20)
add_track(b, 'OSC32_IN', F, (10.30, 22.90), (10.30, 25.10), 0.20)
add_track(b, 'OSC32_IN', F, (10.30, 25.10), (9.725, 25.10), 0.20)
add_track(b, 'OSC32_IN', F, (11.55, 22.90), (11.55, 23.75), 0.20)
add_track(b, 'OSC32_IN', F, (11.55, 23.75), (13.575, 23.75), 0.20)
# OSC32_OUT: Y1.2 -> C30.1 -> U1.4 (detour around C29 / U1 pin 8)
add_track(b, 'OSC32_OUT', F, (9.05, 22.90), (8.20, 22.90), 0.20)
add_track(b, 'OSC32_OUT', F, (8.20, 22.90), (8.20, 22.225), 0.20)
add_track(b, 'OSC32_OUT', F, (8.20, 22.225), (7.20, 22.225), 0.20)
add_track(b, 'OSC32_OUT', F, (8.20, 22.90), (8.20, 26.20), 0.20)
add_track(b, 'OSC32_OUT', F, (8.20, 26.20), (12.45, 26.20), 0.20)
add_track(b, 'OSC32_OUT', F, (12.45, 26.20), (12.45, 24.25), 0.20)
add_track(b, 'OSC32_OUT', F, (12.45, 24.25), (13.575, 24.25), 0.20)
save(b, B)
print("step2 crystal tracks added")
