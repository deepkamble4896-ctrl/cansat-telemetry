"""Definitive raw-text via census: layer sets per via, cross-referenced with
the 95 dangling vias and the 3 keepout vias. Also segment count."""
import re, json, collections

txt = open('full/cansat.kicad_pcb', encoding='utf-8').read()

# parse via blocks: "(via\n ... \t)" — vias are top-level items indented with one tab
via_re = re.compile(r'\n\t\(via\n(.*?)\n\t\)', re.S)
segs = len(re.findall(r'\n\t\(segment\b', txt))
print('segment blocks:', segs)

vias = {}
pat_count = collections.Counter()
for m in via_re.finditer(txt):
    blk = m.group(1)
    at = re.search(r'\(at ([\d.\-]+) ([\d.\-]+)\)', blk)
    size = re.search(r'\(size ([\d.]+)\)', blk)
    drill = re.search(r'\(drill ([\d.]+)\)', blk)
    layers = re.findall(r'"((?:F|In|B)\.Cu)"', blk)
    net = re.search(r'\(net "([^"]*)"\)', blk)
    if not at:
        continue
    key = (round(float(at.group(1)), 4), round(float(at.group(2)), 4))
    lset = ''.join('F' if l == 'F.Cu' else ('1' if l == 'In1.Cu' else ('2' if l == 'In2.Cu' else 'B')) for l in layers)
    vias[key] = (net.group(1) if net else '?', lset, size.group(1) if size else '?', drill.group(1) if drill else '?')
    pat_count[lset] += 1

print('via blocks parsed:', len(vias))
print('layer-set patterns:', dict(pat_count))
sz = collections.Counter((v[2], v[3]) for v in vias.values())
print('size/drill census:', dict(sz))

d = json.load(open('generated/pcb/drc_4l_baseline.json'))
dang = [v for v in d['violations'] if v['type'] == 'via_dangling']
print('=== dangling vias: layer sets ===')
dc = collections.Counter()
dnets = collections.Counter()
for v in dang:
    it = v['items'][0]
    k = (round(it['pos']['x'], 4), round(it['pos']['y'], 4))
    info = vias.get(k)
    dc[info[1] if info else 'NOT_FOUND'] += 1
    dnets[info[0] if info else '?'] += 1
print(dict(dc), dict(dnets))

print('=== keepout vias ===')
for k in [(18.705, 41.8891), (25.045, 47.495), (27.15, 47.0)]:
    kk = (round(k[0], 4), round(k[1], 4))
    # try exact from file
    found = None
    for vk, v in vias.items():
        if abs(vk[0]-k[0]) < 0.001 and abs(vk[1]-k[1]) < 0.001:
            found = (vk, v)
    print(k, '->', found)

print('=== sample of non-dangling vias with F-only or B-only layers ===')
n = 0
for k, v in vias.items():
    if v[1] in ('F', 'B', 'F1', 'F2', '1B', '2B') and n < 8:
        print(k, v)
        n += 1
