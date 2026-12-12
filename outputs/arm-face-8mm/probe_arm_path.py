import FreeCAD as App
import Part
V = App.Vector
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

names = ["ShellRightJ", "PendulumFrame", "GArmGearR", "GSideExtR", "CapR", "GArmR",
         "GOutputSpacerR", "SideMotorR", "GArmPinionR"]
sh = {n: world(n) for n in names}
for n, s in sh.items():
    b = s.BoundBox
    print(f"{n:16} X {b.XMin:7.1f}..{b.XMax:6.1f} Y {b.YMin:6.1f}..{b.YMax:5.1f} Z {b.ZMin:6.1f}..{b.ZMax:5.1f}", flush=True)

def occ(pt, keys):
    hit = []
    v = V(*pt)
    for n in keys:
        if sh[n].isInside(v, 0.2, True):
            hit.append(n[0:4])
    return ",".join(hit) if hit else "."

print("--- axis annulus, r=6.5 sleeve, which x are free of shell/gear/cap/ext ---", flush=True)
for x in range(60, 120, 2):
    # four points around a sleeve of r=6.5
    flags = []
    for ang, (y, z) in enumerate([(6.5, 0), (0, 6.5), (-6.5, 0), (0, -6.5)]):
        flags.append(occ((x, y, z), ["ShellRightJ", "GArmGearR", "CapR", "GSideExtR", "GOutputSpacerR", "GArmR"]))
    print(f"x{x:3} {flags}", flush=True)

print("--- gear interior at x=70, radii ---", flush=True)
for r in (10, 15, 20, 25, 30, 35, 40):
    print(f"r{r:2} {occ((70, 0, -r), ['GArmGearR','PendulumFrame','ShellRightJ'])}", flush=True)

print("--- y=0 plane, x vs z, shell/frame/gear/cap ---", flush=True)
keys = ["ShellRightJ", "PendulumFrame", "GArmGearR", "CapR"]
for z in range(10, -70, -5):
    row = []
    for x in range(50, 130, 5):
        row.append(occ((x, 0, z), keys)[:3])
    print(f"z{z:4} " + " ".join(f"{c:3}" for c in row), flush=True)
print("DONE", flush=True)
