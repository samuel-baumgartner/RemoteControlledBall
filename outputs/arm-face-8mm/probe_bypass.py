import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/elbows-cable-nongui.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

tags = [("G","GArmGearR"),("C","CapR"),("F","PendulumFrame"),("S","ShellRightJ"),("M","SideMotorR")]
parts = [(t, world(n)) for t, n in tags]
V = App.Vector

def who(x, y, z):
    v = V(x, y, z)
    hits = []
    for t, s in parts:
        if t == "S" and (x*x + y*y + z*z) < 80*80:
            continue
        bb = s.BoundBox
        if x < bb.XMin-0.4 or x > bb.XMax+0.4 or y < bb.YMin-0.4 or y > bb.YMax+0.4 or z < bb.ZMin-0.4 or z > bb.ZMax+0.4:
            continue
        if s.isInside(v, 0.05, True):
            hits.append(t)
    return "".join(hits) if hits else "."

print("grid x / y at several z", flush=True)
for z in (6, 18, 30, 42):
    print(f"z{z}", flush=True)
    for y in (22, 30, 38, 46, 54):
        row = " ".join(f"x{x}:{who(x,y,z)}" for x in (64, 70, 76, 82, 86))
        print(f"  y{y:3} {row}", flush=True)
print("DONE", flush=True)
