import sys
sys.path.insert(0, 'tools/stage2')
from helpers import *
B = 'full/cansat.kicad_pcb'
b = load(B)
F = pcbnew.F_Cu; Bk = pcbnew.B_Cu

MOVES = [
    ('G2_DRV', (33.51, 44.07), (32.60, 44.07)),
    ('SD_DAT2', (27.85, 41.394), (27.85, 40.20)),
    ('CS_SD', (26.75, 41.394), (26.75, 40.20)),
    ('CS_SD', (26.606, 40.745), (25.90, 40.00)),
    ('VBAT_ADC', (14.075, 33.20), (13.10, 33.20)),
    ('BUZ_C', (30.70, 15.738), (29.40, 15.74)),
]
for net, old, new in MOVES:
    done = False
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA' and t.GetNetname() == net:
            p = t.GetPosition(); x = p.x / 1e6; y = p.y / 1e6
            if abs(x - old[0]) < 0.02 and abs(y - old[1]) < 0.02:
                add_track(b, net, F, old, new, 0.2)
                add_track(b, net, Bk, old, new, 0.2)
                t.SetPosition(pcbnew.VECTOR2I(int(round(new[0] * 1e6)), int(round(new[1] * 1e6))))
                done = True
                print("moved", net, old, "->", new)
                break
    if not done:
        print("NOT FOUND", net, old)
save(b, B)
