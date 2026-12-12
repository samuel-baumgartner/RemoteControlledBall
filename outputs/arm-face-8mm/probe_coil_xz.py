"""XZ extent of the right spool, and what sits beside it."""
import FreeCAD as App

doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
V = App.Vector

def world(name):
    o = doc.getObject(name)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

frame = world("PendulumFrame")
shell = world("ShellRightJ")
cap = world("CapR")
sweep = world("GArmSweep")
elbow = world("GElbowR")

def tag(x, y, z):
    p = V(x, y, z)
    if frame.isInside(p, 0.2, True):
        return "F"
    if elbow.isInside(p, 0.2, True):
        return "E"
    if cap.isInside(p, 0.2, True):
        return "C"
    if sweep.isInside(p, 0.2, True):
        return "W"
    if shell.isInside(p, 0.2, True):
        return "S"
    if p.Length > 90:
        return "o"
    return "."

print("y=18  rows z, cols x", flush=True)
xs = list(range(24, 70, 2))
print("    " + "".join(f"{x:3d}" for x in xs), flush=True)
for z in range(66, 16, -2):
    print(f"{z:3d} " + "".join(tag(x, 18, z) for x in xs), flush=True)

print("z=42 rows y, cols x", flush=True)
print("    " + "".join(f"{x:3d}" for x in xs), flush=True)
for y in range(0, 48, 2):
    print(f"{y:3d} " + "".join(tag(x, y, 42) for x in xs), flush=True)
print("DONE", flush=True)
