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
        if not (bb.XMin-0.4 <= x <= bb.XMax+0.4 and bb.YMin-0.4 <= y <= bb.YMax+0.4 and bb.ZMin-0.4 <= z <= bb.ZMax+0.4):
            continue
        if s.isInside(v, 0.04, True):
            hits.append(t)
    return "".join(hits) if hits else "."

print("z=5, find a y-gap between frame and gear", flush=True)
for x in (68, 71, 72, 73, 74, 75, 79, 81, 83, 86):
    print(f"x{x:4.0f} " + " ".join(f"y{y}:{who(x,y,5)}" for y in (22, 26, 30, 34, 38, 42, 46)), flush=True)
print("DONE", flush=True)
