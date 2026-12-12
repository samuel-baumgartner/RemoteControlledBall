import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(obj):
    s = obj.Shape.copy()
    s.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * s.Placement
    return s

names = ["ShellRightJ","ShellLeftJ","PendulumFrame","SideMotorR","SideMotorL","MainMotor",
         "GArmR","GArmL","GArmGearR","GArmGearL","Battery","GElbowR","GElbowL",
         "GCncShield1","GCncShield2","GBoard_steck","GBoard_stepdown","WSMotor","GCoins"]
for n in names:
    o = doc.getObject(n)
    if o is None:
        print(n, "MISSING", flush=True)
        continue
    s = world(o)
    b = s.BoundBox
    c = b.Center
    print(f"{n:16} X {b.XMin:7.1f}..{b.XMax:7.1f} Y {b.YMin:7.1f}..{b.YMax:7.1f} Z {b.ZMin:7.1f}..{b.ZMax:7.1f} |c| {(c.x**2+c.y**2+c.z**2)**0.5:6.1f}", flush=True)

shell = world(doc.getObject("ShellRightJ")).fuse(world(doc.getObject("ShellLeftJ")))
rs = sorted(v.Point.Length for v in shell.Vertexes)
print(f"shell verts {len(rs)} rmin {rs[0]:.1f} rmax {rs[-1]:.1f} bbox r {(shell.BoundBox.XLength**2+shell.BoundBox.YLength**2+shell.BoundBox.ZLength**2)**0.5/2:.1f}", flush=True)
er = world(doc.getObject("GElbowR"))
print("elbow solids", len(er.Solids), flush=True)
for i, sol in enumerate(er.Solids):
    b = sol.BoundBox
    print(f"  solid {i} X {b.XMin:.1f}..{b.XMax:.1f} Y {b.YMin:.1f}..{b.YMax:.1f} Z {b.ZMin:.1f}..{b.ZMax:.1f} vol {sol.Volume:.0f}", flush=True)
print("DONE", flush=True)
