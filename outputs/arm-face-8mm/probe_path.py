import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

tags = [("F","PendulumFrame"),("C","CapR"),("G","GArmGearR"),("E","GSideExtR"),
        ("B","PoleBearingR"),("A","GPoleAdapterR"),("M","SideMotorR"),("R","GArmR"),
        ("O","GOutputSpacerR")]
parts = [(t, world(n)) for t, n in tags]
V = App.Vector

def who(x, y, z):
    v = V(x, y, z)
    hits = []
    for t, s in parts:
        bb = s.BoundBox
        if x < bb.XMin-0.3 or x > bb.XMax+0.3 or y < bb.YMin-0.3 or y > bb.YMax+0.3 or z < bb.ZMin-0.3 or z > bb.ZMax+0.3:
            continue
        if s.isInside(v, 0.04, True):
            hits.append(t)
    return "".join(hits) if hits else "."

paths = {
 "up": [(63.5,22,5.8),(74,22,5.2),(86,22,4.2),(86,12,3.6),(86,6.2,3.2),(86,0,3.2),(92,0,3.2),(98.2,0,3.2),(100.8,0.35,0.22),(106,0.35,0.22),(112.1,0.35,0.22),(112.8,22,-38.2)],
 "lo": [(63.5,22,0.2),(74,22,0.6),(86,22,1.2),(86,12,0.2),(86,6.2,-3.2),(86,0,-3.2),(92,0,-3.2),(98.2,0,-3.2),(100.8,-0.35,-0.22),(112.1,-0.35,-0.22),(112.8,15.2,-45)],
}
for name, pts in paths.items():
    print(name, flush=True)
    for p in pts:
        print(f"  {p[0]:6.1f} {p[1]:6.1f} {p[2]:6.1f} {who(*p)}", flush=True)
print("DONE", flush=True)
