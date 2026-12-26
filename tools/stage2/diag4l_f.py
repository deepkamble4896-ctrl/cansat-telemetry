"""Diag 6: sample the partial-work stub pattern (widths, lengths, via offsets,
end connectivity), via sizes, J401 signal pad routing, U1 power stub style."""
import sys, json, re, collections, math
sys.path.insert(0, 'tools/stage2')
import pcbnew

NM = 1_000_000
b = pcbnew.LoadBoard('full/cansat.kicad_pcb')
bak = pcbnew.LoadBoard('full/cansat_pre4layer_planes.kicad_pcb')

def track_sig(t):
    return (round(t.GetStart().x/NM, 4), round(t.GetStart().y/NM, 4),
            round(t.GetEnd().x/NM, 4), round(t.GetEnd().y/NM, 4))

bak_tracks = set()
for t in bak.GetTracks():
    if t.GetClass() != 'PCB_VIA':
        bak_tracks.add(track_sig(t))

pad_centers = set()
via_pos = {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        pp = p.GetPosition()
        pad_centers.add((round(pp.x/NM, 4), round(pp.y/NM, 4)))
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        p = t.GetPosition()
        via_pos[(round(p.x/NM, 4), round(p.y/NM, 4))] = (t.GetNetname(), t.GetWidth())

print('=== new stub tracks (not in backup) ===')
stats = collections.defaultdict(list)
floating = []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        continue
    sig = track_sig(t)
    if sig in bak_tracks:
        continue
    net = t.GetNetname()
    w = t.GetWidth()/NM
    ln = t.GetLength()/NM
    s, e = sig[0], sig[1]
    x1, y1, x2, y2 = t.GetStart().x/NM, t.GetStart().y/NM, t.GetEnd().x/NM, t.GetEnd().y/NM
    s_on_pad = (round(x1, 4), round(y1, 4)) in pad_centers
    e_on_pad = (round(x2, 4), round(y2, 4)) in pad_centers
    s_on_via = (round(x1, 4), round(y1, 4)) in via_pos
    e_on_via = (round(x2, 4), round(y2, 4)) in via_pos
    stats[net].append((w, ln, s_on_pad or s_on_via, e_on_pad or e_on_via))
    if not (s_on_pad or s_on_via) or not (e_on_pad or e_on_via):
        floating.append((net, sig, w))
for net, lst in sorted(stats.items()):
    ws = collections.Counter(round(w, 2) for w, _, _, _ in lst)
    ls = [round(l, 2) for _, l, _, _ in lst]
    bad_ends = sum(1 for _, _, a, bb in lst if not (a and bb))
    print(f'{net}: n={len(lst)} widths={dict(ws)} len range {min(ls)}-{max(ls)}mm bad_ends={bad_ends}')
print('floating new tracks:', floating[:20], '...' if len(floating) > 20 else '')

print('=== via sizes ===')
sz = collections.Counter()
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        sz[t.GetWidth()] += 1
print('current via (width, shape) counts:', dict(sz))
szb = collections.Counter()
for t in bak.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        szb[t.GetWidth()] += 1
print('backup via sizes:', dict(szb))
try:
    print('default via size:', b.GetDesignSettings().GetDefaultViaSize().x/NM, b.GetDesignSettings().GetDefaultViaDrill())
except Exception as ex:
    print('default via size err:', ex)

print('=== J401 signal pad tracks ===')
sig_pads = [(27.85, 41.394, '1 DAT2'), (26.75, 41.394, '2 CS'), (25.65, 41.394, '3 MOSI'),
            (23.45, 41.394, '5 SCK'), (21.25, 41.394, '7 MISO'), (20.15, 41.394, '8 DAT1'),
            (18.25, 51.894, '10 DETECT')]
for (px, py, tag) in sig_pads:
    hits = []
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            continue
        for p in (t.GetStart(), t.GetEnd()):
            if abs(p.x/NM - px) < 0.05 and abs(p.y/NM - py) < 0.05:
                hits.append(f'{t.GetNetname()} w={t.GetWidth()/NM} ({t.GetStart().x/NM:.2f},{t.GetStart().y/NM:.2f})->({t.GetEnd().x/NM:.2f},{t.GetEnd().y/NM:.2f})')
    print(f'J401.{tag}:', hits if hits else 'NOTHING')

print('=== U1 power-pin existing stubs (connected ones) ===')
u1_p = None
for fp in b.GetFootprints():
    if fp.GetReference() == 'U1':
        u1_p = fp
if u1_p:
    print('U1 pos', (u1_p.GetPosition().x/NM, u1_p.GetPosition().y/NM))
    n = 0
    for p in u1_p.Pads():
        net = p.GetNetname()
        if net not in ('GND', '+3V3'):
            continue
        pp = p.GetPosition()
        hits = []
        for t in b.GetTracks():
            if t.GetClass() == 'PCB_VIA':
                continue
            if t.GetNetname() != net:
                continue
            for q in (t.GetStart(), t.GetEnd()):
                if abs(q.x/NM - pp.x/NM) < 0.03 and abs(q.y/NM - pp.y/NM) < 0.03:
                    hits.append(f'w={t.GetWidth()/NM} ({t.GetStart().x/NM:.2f},{t.GetStart().y/NM:.2f})->({t.GetEnd().x/NM:.2f},{t.GetEnd().y/NM:.2f})')
        if hits:
            n += 1
            print(f'  U1.{p.GetNumber()} [{net}] ({pp.x/NM:.2f},{pp.y/NM:.2f}):', hits)
    print('U1 power pins with stubs:', n)
