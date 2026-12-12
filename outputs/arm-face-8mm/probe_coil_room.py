"""What the side and main spools collide with, and where air remains."""
import FreeCAD as App

doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
V = App.Vector

def world(name):
    o = doc.getObject(name)
    if o is None or not hasattr(o, "Shape") or o.Shape.isNull():
        return None
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

ribs = world("GCableRibs")
names = ["PendulumFrame", "CapR", "CapL", "GArmSweep", "GCncShield1", "GCncShield2",
         "GBoard_stepdown", "GElbowR", "GElbowL", "MainMotor", "GArmSaddle",
         "ShellRightJ", "ShellLeftJ", "GElectronicsTrays", "GSwitchKeeperA", "GSwitchKeeperB"]
shapes = {n: world(n) for n in names}
for i, s in enumerate(ribs.Solids):
    print(f"== solid {i} ==", flush=True)
    for n, w in shapes.items():
        if w is None:
            continue
        c = s.common(w)
        if c.Volume > 0.5:
            print(f"  {n} {c.Volume:.0f}", flush=True)

# Air samples in a box around the right spool, above the holder.
print("--- right air (1 = free of frame, ribs, elbow, shell, cap, sweep) ---", flush=True)
blockers = [shapes[n] for n in ("PendulumFrame", "GElbowR", "ShellRightJ", "CapR", "GArmSweep", "GCncShield2")]
for z in (20, 30, 40, 50, 58, 64):
    row = []
    for y in (8, 16, 24, 32, 40):
        cell = []
        for x in (38, 46, 54, 62):
            p = V(x, y, z)
            hit = None
            for n, w in zip(("frame", "elbow", "shell", "cap", "sweep", "board"), blockers):
                if w.isInside(p, 0.3, True):
                    hit = n[0]
                    break
            cell.append(hit or ".")
        row.append("".join(cell))
    print(f"z={z:3d}", " ".join(row), flush=True)

print("--- main air ---", flush=True)
blockers = [shapes[n] for n in ("PendulumFrame", "GCncShield1", "GCncShield2", "GBoard_stepdown", "ShellRightJ")]
for z in (28, 36, 44, 52, 58):
    row = []
    for y in (6, 14, 22, 30, 38):
        cell = []
        for x in (-16, -8, 0, 8, 16):
            p = V(x, y, z)
            hit = None
            for n, w in zip(("frame", "s1", "s2", "step", "shell"), blockers):
                if w.isInside(p, 0.3, True):
                    hit = n[0]
                    break
            cell.append(hit or ".")
        row.append("".join(cell))
    print(f"z={z:3d}", " ".join(row), flush=True)
print("DONE", flush=True)
