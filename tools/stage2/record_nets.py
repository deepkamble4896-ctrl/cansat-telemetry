import sys, json, pcbnew
board_path, out_path = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(board_path)
nets = {}
pads = []
for fp in b.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        net = p.GetNetname()
        pos = p.GetPosition()
        entry = {"ref": ref, "pad": p.GetNumber(), "net": net,
                 "x": round(pos.x/1e6, 4), "y": round(pos.y/1e6, 4)}
        pads.append(entry)
        if net:
            nets.setdefault(net, []).append(f"{ref}.{p.GetNumber()}")
record = {
    "board": board_path,
    "net_count": len(nets),
    "pad_count": len(pads),
    "pads_with_net": sum(1 for p in pads if p["net"]),
    "nets": {k: sorted(v) for k, v in sorted(nets.items())},
    "pads": sorted(pads, key=lambda p: (p["ref"], p["pad"])),
}
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(record, f, indent=1)
print("nets", len(nets), "pads", len(pads), "pads_with_net", record["pads_with_net"])
print("tracks", len(list(b.GetTracks())), "zones", len(list(b.Zones())))
