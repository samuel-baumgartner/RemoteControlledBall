"""Reopen the coloured file and confirm the 6802 drive fits the V2 shell."""
import FreeCAD as App

DOC = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
doc = App.openDocument(DOC)
V = App.Vector

def world(name):
    o = doc.getObject(name)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

shell = world("ShellRightJ")
bearing = world("PoleBearingR")
ext = world("GSideExtR")
gear = world("GArmGearR")
frame = world("PendulumFrame")
elbow = world("GElbowR")
bb = bearing.BoundBox
print("shell", round(shell.Volume, 1), "faces", len(shell.Faces), flush=True)
print("bearing", round(bearing.Volume, 1), "X", round(bb.XMin, 2), round(bb.XMax, 2),
      "R", round(max(bb.YMax, bb.ZMax), 2), doc.getObject("PoleBearingR").Label, flush=True)
print("ext", round(ext.Volume, 1), "valid", ext.isValid(), "solids", len(ext.Solids), flush=True)
print("elbow", doc.getObject("GElbowR").Label, "faces", len(elbow.Faces), flush=True)
print("adapter", round(world("GPoleAdapterR").Volume, 3), doc.getObject("GPoleAdapterR").Label, flush=True)

checks = {
    "seat empty for 24 mm race": not shell.isInside(V(91.5, 0, 11.9), 0.02, True),
    "15 mm journal clears shell": not shell.isInside(V(95.5, 0, 7.4), 0.02, True),
    "17 mm hole wall remains": shell.isInside(V(95.5, 0, 8.7), 0.02, True),
    "no extra shell hole": shell.isInside(V(92, 22, 3), 0.2, True),
    "bearing not in shell": not shell.isInside(V(91.5, 0, 11.5), 0.02, True),
    "inner shaft clear of gear": not gear.isInside(V(80, 0, 0), 0.02, True),
    "gear shaft wall remains": gear.isInside(V(80, 0, 2.2), 0.02, True),
    "inner shaft clear of frame": not frame.isInside(V(63, 0, 0), 0.02, True),
    "journal is extension": ext.isInside(V(92, 0, 6.5), 0.02, True),
    "inner shaft clear of journal": not ext.isInside(V(92, 0, 0), 0.02, True),
}
for name, ok in checks.items():
    print(("OK " if ok else "BAD "), name, flush=True)
for name in ("GCncShield1", "GCncShield2"):
    s = world(name)
    b = s.BoundBox
    print(name, round(s.Volume, 1), round(b.XLength, 2), round(b.YLength, 2), round(b.ZLength, 2), flush=True)
print("DONE", flush=True)
