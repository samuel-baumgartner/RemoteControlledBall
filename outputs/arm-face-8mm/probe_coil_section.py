"""YZ section through the right spool and the main spool."""
import FreeCAD as App

doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
V = App.Vector

def world(name):
    o = doc.getObject(name)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

frame = world("PendulumFrame")
ribs = world("GCableRibs")

def grid(shape, x, ys, zs):
    print(f"x={x}", flush=True)
    print("    " + "".join(f"{y:4d}" for y in ys), flush=True)
    for z in zs:
        row = []
        for y in ys:
            row.append("#" if shape.isInside(V(x, y, z), 0.15, True) else ".")
        print(f"{z:4d} " + " ".join(f"{c}  " for c in row), flush=True)

ys = list(range(0, 42, 2))
zs = list(range(56, 10, -2))
print("RIGHT RIBS", flush=True)
grid(ribs, 45.5, ys, zs)
print("RIGHT FRAME", flush=True)
grid(frame, 45.5, ys, zs)
print("MAIN RIBS x=0", flush=True)
grid(ribs, 0.0, ys, zs)
print("DONE", flush=True)
