import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

V = App.Vector
shell = world("ShellRightJ")
gear = world("GArmGearR")
ext = world("GSideExtR")
bearing = world("PoleBearingR")
print("shell", round(shell.Volume, 1), "faces", len(shell.Faces), flush=True)
print("gear", round(gear.Volume, 1), "faces", len(gear.Faces), flush=True)
print("ext", round(ext.Volume, 1), "solids", len(ext.Solids), "valid", ext.isValid(), flush=True)
print("labels", doc.getObject("GElbowR").Label, flush=True)
checks = {
    "bore groove empty": not ext.isInside(V(90, 0, 3.2), 0.05, True),
    "journal remains": ext.isInside(V(90, 0, 3.78), 0.04, True),
    "split open": not ext.isInside(V(106, 0.42, 0), 0.05, True),
    "shaft solid": gear.isInside(V(90, 0, 0), 0.05, True),
    "bore not race": not bearing.isInside(V(90, 0, 3.2), 0.05, True),
    "old shell hole filled": shell.isInside(V(92, 22, 3), 0.2, True),
}
for name, ok in checks.items():
    print(("OK " if ok else "BAD "), name, flush=True)
for name in ("GCncShield1", "GCncShield2"):
    s = world(name)
    b = s.BoundBox
    print(name, round(s.Volume, 1), round(b.XLength, 2), round(b.YLength, 2), round(b.ZLength, 2), flush=True)
print("DONE", flush=True)
