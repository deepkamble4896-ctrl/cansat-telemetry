import subprocess, json, os, collections
import pcbnew

KICAD_CLI = r"D:\00ddk\00EDA PCB\bin\kicad-cli.exe"
NM = 1_000_000

def load(path):
    b = pcbnew.LoadBoard(path)
    if b is None: raise RuntimeError("load failed "+path)
    return b

def save(b, path):
    pcbnew.SaveBoard(path, b)

def add_track(b, net, layer, p1, p2, width):
    n = b.FindNet(net)
    if n is None: raise RuntimeError("no net "+net)
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(int(round(p1[0]*NM)), int(round(p1[1]*NM))))
    t.SetEnd(pcbnew.VECTOR2I(int(round(p2[0]*NM)), int(round(p2[1]*NM))))
    t.SetLayer(layer)
    t.SetWidth(int(round(width*NM)))
    t.SetNet(n)
    b.Add(t)
    return t

def add_via(b, net, p, size=0.6, drill=0.3):
    n = b.FindNet(net)
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(int(round(p[0]*NM)), int(round(p[1]*NM))))
    v.SetWidth(int(round(size*NM)))
    v.SetDrill(int(round(drill*NM)))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerSet(pcbnew.LSET.AllCuMask())
    v.SetNet(n)
    b.Add(v)
    return v

def drc(board_path, out_json, refill=False, parity=True, save_board=False):
    cmd = [KICAD_CLI, "pcb", "drc", "--severity-all", "--format", "json", "-o", out_json]
    if parity: cmd.append("--schematic-parity")
    if refill: cmd.append("--refill-zones")
    if save_board: cmd.append("--save-board")
    cmd.append(board_path)
    p = subprocess.run(cmd, capture_output=True, text=True)
    print(p.stdout.strip())
    if p.stderr.strip(): print(p.stderr.strip())
    d = json.load(open(out_json))
    return d

def summarize(d, verbose=False):
    c = collections.Counter(v['type'] for v in d.get('violations', []))
    unconn = len(d.get('unconnected_items', []))
    parity = d.get('schematic_parity', [])
    print("violations:", dict(c))
    print("unconnected_items:", unconn, "schematic_parity:", len(parity))
    if verbose:
        for v in d.get('violations', []):
            if v['type'] not in ('silk_over_copper','silk_overlap','silk_edge_clearance'):
                print(" ", v['type'], v['severity'], v['description'], [i['description'] for i in v['items']])
    return c, unconn
