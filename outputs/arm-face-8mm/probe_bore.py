import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

tags = [
    ("E", "GSideExtR"),
    ("G", "GArmGearR"),
    ("B", "PoleBearingR"),
    ("A", "GPoleAdapterR"),
    ("O", "GOutputSpacerR"),
    ("C", "CapR"),
    ("R", "GArmR"),
]
parts = [(t, world(n)) for t, n in tags]
V = App.Vector

def who(x, y, z):
    v = V(x, y, z)
    hits = [t for t, s in parts if s.isInside(v, 0.04, True)]
    return "".join(hits) if hits else "."

print("RADIAL +z, y=0", flush=True)
for x in (80, 88, 90, 96, 99, 102, 106, 110):
    bits = []
    for r in (0, 0.5, 1.0, 1.5, 2.0, 2.4, 2.7, 3.0, 3.5, 3.9, 4.3, 5.0):
        bits.append(f"{r:.1f}{who(x,0,r)}")
    print(f"x{x:3} " + " ".join(bits), flush=True)

print("AXIS and split plane", flush=True)
for x in range(76, 114, 2):
    print(f"x{x:3} z0 {who(x,0,0):4} z0.5 {who(x,0,0.5):4} z1.2 {who(x,0,1.2):4} z3.2 {who(x,0,3.2):4} y2z0 {who(x,2,0):4}", flush=True)
print("DONE", flush=True)
