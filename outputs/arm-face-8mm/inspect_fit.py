import FreeCAD as App
doc=App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_armface8.FCStd")
for n in ["GBoard_cnc","GArmR","GArmL","SideMotorR","SideMotorL","GArmGearR","PendulumFrame","MainMotor","Battery"]:
    o=doc.getObject(n)
    if o is None:
        print(n, "MISSING"); continue
    s=o.Shape.copy(); s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement
    b=s.BoundBox
    print(f"{n} solids={len(s.Solids)} vol={s.Volume:.0f} X {b.XMin:.1f}..{b.XMax:.1f} Y {b.YMin:.1f}..{b.YMax:.1f} Z {b.ZMin:.1f}..{b.ZMax:.1f}")
print("DONE")
