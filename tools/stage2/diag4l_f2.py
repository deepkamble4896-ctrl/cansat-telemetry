"""Diag 6b: minimal — new stub track stats + via sizes only."""
import sys, collections
sys.path.insert(0, 'tools/stage2')
import pcbnew

NM = 1_000_000
b = pcbnew.LoadBoard('full/cansat.kicad_pcb')
print('loaded board', flush=True)

pad_centers = set()
via_pos = set()
for fp in b.GetFootprints():
    for p in fp.Pads():
        pp = p.GetPosition()
        pad_centers.add((round(pp.x/NM, 4), round(pp.y/NM, 4)))
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        p = t.GetPosition()
        via_pos.add((round(p.x/NM, 4), round(p.y/NM, 4)))
print('indices built', flush=True)

bak_sig = set()
for t in pcbnew.LoadBoard('full/cansat_pre4layer_planes.kicad_pcb').GetTracks():
    if t.GetClass() != 'PCB_VIA':
        bak_sig.add((round(t.GetStart().x/NM, 4), round(t.GetStart().y/NM, 4),
                     round(t.GetEnd().x/NM, 4), round(t.GetEnd().y/NM, 4)))
print('backup sigs', len(bak_sig), flush=True)

stats = collections.defaultdict(list)
floating = []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        continue
    sig = (round(t.GetStart().x/NM, 4), round(t.GetStart().y/NM, 4),
           round(t.GetEnd().x/NM, 4), round(t.GetEnd().y/NM, 4))
    if sig in bak_sig:
        continue
    net = t.GetNetname()
    w = t.GetWidth()/NM
    ln = t.GetLength()/NM
    x1, y1, x2, y2 = t.GetStart().x/NM, t.GetStart().y/NM, t.GetEnd().x/NM, t.GetEnd().y/NM
    a = (round(x1, 4), round(y1, 4)) in pad_centers or (round(x1, 4), round(y1, 4)) in via_pos
    bb = (round(x2, 4), round(y2, 4)) in pad_centers or (round(x2, 4), round(y2, 4)) in via_pos
    stats[net].append((w, ln, a, bb))
    if not (a and bb):
        floating.append((net, sig, round(w, 2)))
for net, lst in sorted(stats.items()):
    ws = collections.Counter(round(w, 2) for w, _, _, _ in lst)
    ls = [round(l, 2) for _, l, _, _ in lst]
    bad = sum(1 for _, _, a, bb in lst if not (a and bb))
    print(f'{net}: n={len(lst)} widths={dict(ws)} len {min(ls)}-{max(ls)} bad_ends={bad}', flush=True)
print('floating:', floating, flush=True)

sz = collections.Counter()
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        sz[round(t.GetWidth()/NM, 3)] += 1
print('via widths:', dict(sz), flush=True)
