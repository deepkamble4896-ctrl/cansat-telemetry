"""Diag 4: top_keepout geometry, zone count, stub-track connectivity of the
3 keepout vias, U501 area details, and dump the 61 pads needing stubs."""
import sys, json, re, collections
sys.path.insert(0, 'tools/stage2')
import pcbnew

NM = 1_000_000
txt = open('full/cansat.kicad_pcb', encoding='utf-8').read()

print('=== zone count in file vs pcbnew ===')
print('file (zone count:', len(re.findall(r'\(zone\b', txt)), ')')
b = pcbnew.LoadBoard('full/cansat.kicad_pcb')
print('pcbnew zones:', [z.GetZoneName() for z in b.Zones()])

print('=== top_keepout block ===')
i = txt.find('"top_keepout"')
# find the enclosing (zone ... ) block: search backwards for '(zone'
zs = txt.rfind('(zone', 0, i)
# find matching close: count parens
depth = 0; j = zs
while j < len(txt):
    if txt[j] == '(':
        depth += 1
    elif txt[j] == ')':
        depth -= 1
        if depth == 0:
            break
    j += 1
blk = txt[zs:j+1]
print('block length', len(blk))
lay = re.findall(r'\(layer "([^"]+)"\)', blk)
print('layers mentioned:', lay)
pts = re.findall(r'\(xy ([\d.\-]+) ([\d.\-]+)\)', blk)
print('polygon pts (%d):' % len(pts), pts[:20])
ko = re.search(r'\(keepout[^)]*\)', blk)
print('keepout flags:', ko.group(0) if ko else None)
# is it inside J401 footprint block?
j4 = txt.find('(footprint', 0, i)
j4e_candidates = [m.start() for m in re.finditer(r'\n  \(footprint ', txt)]
n_before = sum(1 for m in re.finditer(r'\(footprint\b', txt) if m.start() < i)
n_after = sum(1 for m in re.finditer(r'\(footprint\b', txt) if m.start() > i)
print('footprint tokens before top_keepout:', n_before, 'after:', n_after)
# where is J401 relative?
jj = txt.find('"J401"')
print('J401 at char', jj, '| top_keepout at char', i)

print('=== tracks touching the 3 keepout vias ===')
kv = [(18.705025, 41.889075, 'GND'), (25.044975, 47.494975, 'GND'), (27.15, 47.0, '+3V3')]
for (x, y, net) in kv:
    hits = []
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            continue
        for p in (t.GetStart(), t.GetEnd()):
            if abs(p.x/NM - x) < 0.02 and abs(p.y/NM - y) < 0.02:
                hits.append((t.GetNetname(), round(t.GetStart().x/NM,3), round(t.GetStart().y/NM,3),
                             round(t.GetEnd().x/NM,3), round(t.GetEnd().y/NM,3), round(t.GetWidth()/NM,3)))
    print(f'via ({x},{y},{net}): touching tracks =', hits)

print('=== via at (12.91, 8.49)? ===')
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        p = t.GetPosition()
        if abs(p.x/NM - 12.91) < 0.05 and abs(p.y/NM - 8.49) < 0.05:
            print('via found:', t.GetNetname(), (p.x/NM, p.y/NM))

print('=== GND tracks touching U501.1 (13.61,6.44) or pad5 (15.56,8.49) or pad7 (14.26,8.49) ===')
for (px, py, tag) in [(13.61, 6.44, 'pad1'), (15.56, 8.49, 'pad5'), (14.26, 8.49, 'pad7')]:
    hits = []
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA' or t.GetNetname() != 'GND':
            continue
        for p in (t.GetStart(), t.GetEnd()):
            if abs(p.x/NM - px) < 0.03 and abs(p.y/NM - py) < 0.03:
                hits.append((round(t.GetStart().x/NM,3), round(t.GetStart().y/NM,3),
                             round(t.GetEnd().x/NM,3), round(t.GetEnd().y/NM,3)))
    print(tag, 'GND track ends:', hits)

print('=== dump pads needing stubs ===')
d = json.load(open('generated/pcb/drc_4l_baseline.json'))
need = []
seen = set()
for u in d['unconnected_items']:
    for it in u['items']:
        m = re.match(r'Pad (\S+) \[(.*?)\] of (\S+)', it['description'])
        if m:
            ref, net, pin = m.group(3), m.group(2), m.group(1)
            key = (ref, pin)
            if key in seen:
                continue
            seen.add(key)
            need.append({'ref': ref, 'pin': pin, 'net': net})
pos = {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        pos[(fp.GetReference(), p.GetNumber())] = (p.GetPosition().x/NM, p.GetPosition().y/NM, str(p.GetLayer()) if hasattr(p,'GetLayer') else '')
out = []
for n in need:
    if n['net'] in ('GND', '+3V3'):
        xy = pos.get((n['ref'], n['pin']))
        out.append({**n, 'x': xy[0] if xy else None, 'y': xy[1] if xy else None})
json.dump(out, open('generated/pcb/step3_pads.json', 'w'), indent=1)
print('pads needing stubs:', len(out), '(saved to generated/pcb/step3_pads.json)')
g = [o for o in out if o['net'] == 'GND']
p = [o for o in out if o['net'] == '+3V3']
print('GND:', len(g), '+3V3:', len(p))
print('missing positions:', [o for o in out if o['x'] is None])
