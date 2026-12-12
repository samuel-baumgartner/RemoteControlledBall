import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

tags = [
    ("E", "GSideExtR"), ("G", "GArmGearR"), ("B", "PoleBearingR"),
    ("A", "GPoleAdapterR"), ("C", "CapR"), ("F", "PendulumFrame"),
    ("M", "SideMotorR"), ("S", "ShellRightJ"), ("R", "GArmR"),
]
parts = [(t, world(n)) for t, n in tags]
V = App.Vector

def who(x, y, z):
    v = V(x, y, z)
    hits = []
    for t, s in parts:
        if t == "S" and x < 90 and (y*y + z*z) < 60*60:
            continue
        bb = s.BoundBox
        if x < bb.XMin-0.2 or x > bb.XMax+0.2 or y < bb.YMin-0.2 or y > bb.YMax+0.2 or z < bb.ZMin-0.2 or z > bb.ZMax+0.2:
            continue
        if s.isInside(v, 0.05, True):
            hits.append(t)
    return "".join(hits) if hits else "."

print("around extension OD, +y toward the motor", flush=True)
for x in (78, 81, 83, 84.8, 86.2):
    bits = []
    for y, z in ((0, 5.6), (0, 7), (0, 10), (6, 0), (8, 0), (12, 3), (18, 3), (22, 3)):
        bits.append(f"({y},{z}){who(x,y,z)}")
    print(f"x{x:5.1f} " + " ".join(bits), flush=True)

print("motor line y=22 z=3", flush=True)
for x in (58, 64, 70, 76, 80, 84, 88):
    print(f"  x{x} {who(x, 22, 3)}", flush=True)

print("toward axle at x=82", flush=True)
for y in (0, 4, 6, 8, 10, 14, 18, 22):
    print(f"  y{y} z3 {who(82, y, 3)}  z8 {who(82, y, 8)}", flush=True)
print("DONE", flush=True)
