import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
V = App.Vector

def world(name):
    o = doc.getObject(name)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

gear = world("GArmGearR")
elbow = world("GElbowR")
ext = world("GSideExtR")
points = {
    "gear wall beside the flat": gear.isInside(V(80, 2.2, 0), 0.02, True),
    "gear bore": not gear.isInside(V(80, 0, 0), 0.02, True),
    "motor pulley": elbow.isInside(V(59.4, 22, 3), 0.05, True),
    "shaft pulley": elbow.isInside(V(59.4, 0, 4.5), 0.05, True),
    "sun pulley": elbow.isInside(V(114.2, 0, 6.5), 0.05, True),
    "elbow pulley": elbow.isInside(V(114.2, 22, -45 + 10), 0.05, True),
    "inner shaft": elbow.isInside(V(100, 0, 0), 0.02, True),
    "head cleared": not ext.isInside(V(105, 0, 0), 0.02, True),
    "head wall": ext.isInside(V(105, 0, 2.4), 0.02, True),
}
for name, ok in points.items():
    print(("OK " if ok else "BAD "), name, flush=True)
print("DONE", flush=True)
