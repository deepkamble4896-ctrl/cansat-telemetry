import sys
sys.path.insert(0, 'tools/stage2')
from helpers import *
B = 'full/cansat.kicad_pcb'
b = load(B)
F = pcbnew.F_Cu; Bk = pcbnew.B_Cu

# --- SW_X 1.0 mm (0.6 neck at U7.1); routed below D1 to avoid D1.1/B5_OUT ---
add_track(b, 'SW_X', F, (15.688, 38.10), (15.688, 40.07), 1.00)
add_track(b, 'SW_X', F, (15.688, 40.07), (22.473, 40.07), 1.00)
add_track(b, 'SW_X', F, (22.473, 40.07), (22.473, 38.05), 1.00)
add_track(b, 'SW_X', F, (22.473, 38.05), (23.75, 38.05), 1.00)
add_track(b, 'SW_X', F, (23.75, 38.05), (23.75, 37.15), 1.00)
add_track(b, 'SW_X', F, (23.75, 37.15), (25.163, 37.15), 0.60)

# --- B5_OUT 1.0 mm (boost local: D1.1, C10.1, C11.1, R16.1) ---
# D1.1 -> C11.1 -> R16.1 on top through the row1/row2 channel at y=36.37
add_track(b, 'B5_OUT', F, (18.473, 38.05), (18.473, 36.37), 1.00)
add_track(b, 'B5_OUT', F, (18.473, 36.37), (19.865, 36.37), 1.00)
add_track(b, 'B5_OUT', F, (19.865, 36.37), (19.865, 35.10), 1.00)
add_track(b, 'B5_OUT', F, (19.865, 36.37), (22.60, 36.37), 1.00)
add_track(b, 'B5_OUT', F, (22.60, 36.37), (22.60, 35.10), 1.00)
# C10.1 via below the pad, B.Cu 1.0 mm to the via under the C11.1 branch
add_track(b, 'B5_OUT', F, (16.27, 34.87), (16.27, 35.90), 0.60)
add_via(b, 'B5_OUT', (16.27, 35.90))
add_track(b, 'B5_OUT', Bk, (16.27, 35.90), (19.865, 36.10), 1.00)
add_via(b, 'B5_OUT', (19.865, 36.10))

# --- VBAT_SYS 1.0 mm (boost local: L1.1, C7.1, C6.1, U7.5) ---
add_track(b, 'VBAT_SYS', F, (9.713, 38.10), (9.385, 35.10), 1.00)
add_track(b, 'VBAT_SYS', F, (9.713, 38.10), (12.63, 38.10), 1.00)
add_track(b, 'VBAT_SYS', F, (12.63, 38.10), (12.63, 34.87), 1.00)
add_track(b, 'VBAT_SYS', F, (27.438, 38.10), (29.00, 38.10), 0.60)
add_via(b, 'VBAT_SYS', (29.00, 38.10))
add_track(b, 'VBAT_SYS', Bk, (29.00, 38.10), (12.63, 38.10), 1.00)
add_via(b, 'VBAT_SYS', (12.63, 38.10))

# --- FB_NODE 0.2 mm ---
add_track(b, 'FB_NODE', F, (24.665, 35.10), (26.215, 35.10), 0.20)
add_track(b, 'FB_NODE', F, (26.215, 35.10), (26.30, 35.10), 0.20)
add_track(b, 'FB_NODE', F, (26.30, 35.10), (26.30, 39.70), 0.20)
add_track(b, 'FB_NODE', F, (26.30, 39.70), (25.163, 39.70), 0.20)
add_track(b, 'FB_NODE', F, (25.163, 39.70), (25.163, 39.05), 0.20)

save(b, B)
print("step3 boost tracks added")
