import sys, json
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
refs = sys.argv[2].split(',') if len(sys.argv)>2 else None
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if refs and ref not in refs: continue
    print(f"== {ref} {fp.GetFPIDAsString()} layer={b.GetLayerName(fp.GetLayer())} pos=({fp.GetPosition().x/1e6:.3f},{fp.GetPosition().y/1e6:.3f}) rot={fp.GetOrientationDegrees()}")
    for p in fp.Pads():
        pos = p.GetPosition(); sz = p.GetSize()
        print(f"  {p.GetNumber():>3} net={p.GetNetname():<14} pos=({pos.x/1e6:.3f},{pos.y/1e6:.3f}) size=({sz.x/1e6:.3f},{sz.y/1e6:.3f}) rot={p.GetOrientationDegrees():.1f} drill={p.GetDrillSize().x/1e6:.2f} layers={p.GetLayerSet().Seq()}")
