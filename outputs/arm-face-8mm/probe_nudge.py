import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/elbows-cable-nongui.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

tags = [("G","GArmGearR"),("C","CapR"),("F","PendulumFrame"),("S","ShellRightJ")]
parts = [(t, world(n)) for t, n in tags]
V = App.Vector

def who(x, y, z):
    v = V(x, y, z)
    hits = []
    for t, s in parts:
        bb = s.BoundBox
        if x < bb.XMin-0.3 or x > bb.XMax+0.3 or y < bb.YMin-0.3 or y > bb.YMax+0.3 or z < bb.ZMin-0.3 or z > bb.ZMax+0.3:
            continue
        if s.isInside(v, 0.05, True):
            hits.append(t)
    return "".join(hits) if hits else "."

print("z sweep at y=22", flush=True)
for z in (4, 6, 8, 10, 12, 14):
    print(f"z{z:2} " + " ".join(f"{x}:{who(x,22,z)}" for x in (64, 70, 74, 76, 78, 82, 86)), flush=True)
print("y sweep at z=10", flush=True)
for y in (16, 18, 20, 22, 24, 26):
    print(f"y{y:2} " + " ".join(f"{x}:{who(x,y,10)}" for x in (70, 75, 78, 82, 86)), flush=True)
print("DONE", flush=True)
