import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
V = App.Vector

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

parts = {n: world(n) for n in ["GArmGearR","GSideExtR","PoleBearingR","ShellRightJ","CapR","PendulumFrame","SideMotorR"]}

def tag(x, y, z):
    v = V(x, y, z)
    hits = []
    for n, s in parts.items():
        if s.isInside(v, 0.1, True):
            hits.append(n[0])
    return "".join(hits) if hits else "."

print("x=80, z=3, y sweep", flush=True)
for y in range(0, 26, 2):
    print(f"  y{y:2} {tag(80, y, 3)}", flush=True)
print("x=84 z=3", flush=True)
for y in range(0, 26, 2):
    print(f"  y{y:2} {tag(84, y, 3)}", flush=True)
print("along proposed wall y=0 z=3.2", flush=True)
for x in range(76, 112, 2):
    print(f"  x{x} {tag(x, 0, 3.2)}", flush=True)
print("DONE", flush=True)
