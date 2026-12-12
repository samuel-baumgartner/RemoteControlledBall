import FreeCAD as App
p="/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
doc=App.openDocument(p)
def world(o):
    s=o.Shape.copy()
    s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement
    return s
for n in ["GCncShield1","GCncShield2","GElbowR","GElbowL","PendulumFrame","GBoard_steck"]:
    o=doc.getObject(n)
    if not o:
        print(n,"MISSING"); continue
    s=world(o); b=s.BoundBox
    print(f"{n} label={o.Label!r} solids={len(s.Solids)} vol={s.Volume:.0f} X {b.XMin:.1f}..{b.XMax:.1f} Y {b.YMin:.1f}..{b.YMax:.1f} Z {b.ZMin:.1f}..{b.ZMax:.1f}")
    for i,sol in enumerate(sorted(s.Solids, key=lambda q:-q.Volume)[:6]):
        bb=sol.BoundBox
        print(f"  s{i} vol={sol.Volume:.0f} X {bb.XMin:.1f}..{bb.XMax:.1f} Y {bb.YMin:.1f}..{bb.YMax:.1f} Z {bb.ZMin:.1f}..{bb.ZMax:.1f}")
print("DONE")
