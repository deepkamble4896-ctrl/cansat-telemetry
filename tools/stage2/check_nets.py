"""Compare net/pad assignments against the pre-route record and summarise DRC."""
import sys, json, subprocess, collections
sys.path.insert(0, 'tools/stage2')
import pcbnew

REC = 'generated/pcb/preroute_record.json'
BOARD = 'full/cansat.kicad_pcb'
rec = json.load(open(REC))
b = pcbnew.LoadBoard(BOARD)
cur = {}
pads = 0
for fp in b.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        pads += 1
        n = p.GetNetname()
        if n:
            cur.setdefault(n, []).append(f"{ref}.{p.GetNumber()}")
cur = {k: sorted(v) for k, v in cur.items()}
print("record nets:", rec["net_count"], "current nets:", len(cur))
missing = sorted(set(rec["nets"]) - set(cur))
extra = sorted(set(cur) - set(rec["nets"]))
print("missing nets:", missing)
print("extra nets:", extra)
diff = 0
for n in sorted(set(rec["nets"]) & set(cur)):
    if rec["nets"][n] != cur[n]:
        diff += 1
        a = set(rec["nets"][n]); c = set(cur[n])
        print(" net", n, "record-only", sorted(a - c), "current-only", sorted(c - a))
print("nets with pad-assignment differences:", diff)
print("current pad count:", pads, "record pad count:", rec["pad_count"])
