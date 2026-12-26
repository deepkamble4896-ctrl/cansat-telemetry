import sys
sys.path.insert(0, 'tools/stage2')
from helpers import *
B = 'full/cansat.kicad_pcb'
b = load(B)
F = pcbnew.F_Cu; Bk = pcbnew.B_Cu

# --- CELL_P: rip up the old detour and reroute at x=31.0 / y=40.3 so it does
#     not block the battery-protection area (BATT_N / BAT_MID). ---
old = [t for t in b.GetTracks() if t.GetClass() != 'PCB_VIA' and t.GetNetname() == 'CELL_P']
print("removing old CELL_P tracks:", len(old))
for t in old:
    b.Remove(t)
add_track(b, 'CELL_P', F, (36.0, 51.05), (31.0, 51.05), 1.00)
add_track(b, 'CELL_P', F, (31.0, 51.05), (31.0, 40.30), 1.00)
add_track(b, 'CELL_P', F, (31.0, 40.30), (40.13, 40.30), 1.00)
add_track(b, 'CELL_P', F, (40.13, 40.30), (40.54, 43.00), 1.00)

# --- BAT_MID (Q1.1 <-> Q1.8) 1.0 mm via bottom layer ---
add_via(b, 'BAT_MID', (34.34, 44.90))
add_track(b, 'BAT_MID', F, (34.34, 45.73), (34.34, 44.90), 0.40)
add_via(b, 'BAT_MID', (38.50, 46.00))
add_track(b, 'BAT_MID', F, (40.06, 45.73), (38.50, 45.73), 0.40)
add_track(b, 'BAT_MID', F, (38.50, 45.73), (38.50, 46.00), 0.40)
add_track(b, 'BAT_MID', Bk, (34.34, 44.90), (34.34, 47.90), 1.00)
add_track(b, 'BAT_MID', Bk, (34.34, 47.90), (38.50, 47.90), 1.00)
add_track(b, 'BAT_MID', Bk, (38.50, 47.90), (38.50, 46.00), 1.00)

# --- BATT_N (U9.6, Q1.2/Q1.3, C3.2, J6.2, R10.2) 1.0 mm ---
add_via(b, 'BATT_N', (36.44, 41.35))
add_track(b, 'BATT_N', F, (36.44, 42.05), (36.44, 41.35), 0.60)
add_track(b, 'BATT_N', Bk, (36.44, 41.35), (36.44, 43.90), 1.00)
add_track(b, 'BATT_N', Bk, (36.44, 43.90), (35.62, 43.90), 1.00)
add_track(b, 'BATT_N', Bk, (35.62, 43.90), (35.62, 45.90), 1.00)
add_track(b, 'BATT_N', Bk, (35.62, 45.90), (35.62, 46.60), 1.00)
add_via(b, 'BATT_N', (35.62, 46.60))
add_track(b, 'BATT_N', F, (35.62, 46.60), (34.34, 46.60), 0.40)
add_track(b, 'BATT_N', F, (34.34, 46.38), (32.80, 46.38), 0.40)
add_track(b, 'BATT_N', F, (34.34, 47.02), (32.80, 47.02), 0.40)
add_track(b, 'BATT_N', F, (32.80, 46.38), (32.80, 48.90), 1.00)
add_track(b, 'BATT_N', F, (32.80, 48.90), (38.00, 48.90), 1.00)
add_track(b, 'BATT_N', F, (38.00, 48.90), (38.00, 51.05), 1.00)
add_track(b, 'BATT_N', Bk, (38.00, 51.05), (38.00, 54.20), 1.00)
add_track(b, 'BATT_N', Bk, (38.00, 54.20), (42.75, 54.30), 1.00)
add_via(b, 'BATT_N', (42.75, 54.30))
add_track(b, 'BATT_N', F, (43.40, 53.42), (42.75, 54.30), 0.60)

# --- VBAT_SYS remaining: U6.1, TP3.1, R5.1 ---
add_via(b, 'VBAT_SYS', (29.00, 29.80))
add_track(b, 'VBAT_SYS', F, (28.95, 30.823), (29.00, 29.80), 0.60)
add_track(b, 'VBAT_SYS', Bk, (29.00, 29.80), (28.00, 29.80), 1.00)
add_track(b, 'VBAT_SYS', Bk, (28.00, 29.80), (28.00, 30.60), 1.00)
add_via(b, 'VBAT_SYS', (34.30, 15.50))
add_track(b, 'VBAT_SYS', F, (33.90, 14.15), (34.30, 15.50), 0.60)
add_via(b, 'VBAT_SYS', (39.075, 15.50))
add_track(b, 'VBAT_SYS', F, (39.075, 16.50), (39.075, 15.50), 0.60)
add_track(b, 'VBAT_SYS', Bk, (34.30, 15.50), (39.075, 15.50), 1.00)
add_track(b, 'VBAT_SYS', Bk, (39.075, 15.50), (39.075, 26.40), 1.00)

# --- VBUS: J1.A4 -> D2.1 (top), D2.1 -> via at (12.0,32.0) ---
add_track(b, 'VBUS', F, (7.355, 31.60), (8.70, 31.60), 0.50)
add_track(b, 'VBUS', F, (8.70, 31.60), (10.55, 32.078), 1.00)

save(b, B)
print("step4c manual power routes added")
