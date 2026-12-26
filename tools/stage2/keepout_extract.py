"""Extract all keepout zone geometries (embedded in footprints or board-level)
with owning footprint reference and absolute polygon points."""
import re

txt = open('full/cansat.kicad_pcb', encoding='utf-8').read()

# find footprint blocks: (footprint ... with reference
# KiCad 10 format: (footprint "Lib:Name" ... (property "Reference" "J401" ...
# Let's locate each '(footprint ' occurrence and the following reference property.
fp_spans = []
for m in re.finditer(r'\n\t\(footprint ', txt):
    start = m.start()
    # find next footprint or end
    nxt = txt.find('\n\t(footprint ', start + 1)
    if nxt == -1:
        nxt = len(txt)
    fp_spans.append((start, nxt))

def ref_of(pos):
    for (s, e) in fp_spans:
        if s <= pos < e:
            seg = txt[s:e]
            m = re.search(r'\(property "Reference" "([^"]+)"', seg)
            if m:
                return m.group(1)
            m = re.search(r'reference "([^"]+)"', seg)
            if m:
                return m.group(1)
            return '?'
    return 'BOARD'

# find all zone blocks (any indentation)
zones = []
for m in re.finditer(r'\n+\t*\(zone\b', txt):
    start = m.start()
    # bracket-match to find zone end
    depth = 0
    i = txt.find('(', start)
    j = i
    while j < len(txt):
        if txt[j] == '(':
            depth += 1
        elif txt[j] == ')':
            depth -= 1
            if depth == 0:
                break
        j += 1
    block = txt[i:j+1]
    zones.append((start, block))

print('total zone blocks:', len(zones))
for (pos, blk) in zones:
    is_keepout = '(keepout' in blk
    name_m = re.search(r'\(name "([^"]*)"\)', blk)
    name = name_m.group(1) if name_m else ''
    layer_m = re.search(r'\(layer "([^"]+)"\)', blk)
    layer = layer_m.group(1) if layer_m else '?'
    # polygon points
    polys = re.findall(r'\(polygon\s+([^)]*(?:\([^)]*\)[^)]*)*)\)', blk)
    pts = []
    pm = re.search(r'\(polygon\s+(.*)\)\s*\)', blk, re.S)
    # simpler: find all (xy X Y) or (pts (xy..)...) patterns
    xy = re.findall(r'\(xy ([\d.\-]+) ([\d.\-]+)\)', blk)
    pts = [(float(a), float(b)) for a, b in xy]
    tag = 'KEEP' if is_keepout else '    '
    print(f'{tag} zone name={name!r} layer={layer} owner={ref_of(pos)} npts={len(pts)}')
    if is_keepout and pts:
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        print(f'      bbox x[{min(xs):.3f},{max(xs):.3f}] y[{min(ys):.3f},{max(ys):.3f}]')
        print(f'      pts={[(round(a,3),round(b,3)) for a,b in pts]}')
