import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

ext = world("GSideExtR")
gear = world("GArmGearR")
brg = world("PoleBearingR")
V = App.Vector
print("ext vs gear", ext.common(gear).Volume, flush=True)
print("ext vs bearing", ext.common(brg).Volume, flush=True)

def inside(sh, x, y, z):
    return sh.isInside(V(x, y, z), 0.08, True)

print("XZ plane y=0, E=ext G=gear B=bearing", flush=True)
print("     " + "".join(f"{x:4d}" for x in range(76, 116, 2)))
for z10 in range(40, -42, -4):
    z = z10 / 10
    row = []
    for x in range(76, 116, 2):
        ch = "."
        if inside(ext, x, 0, z):
            ch = "E"
        elif inside(gear, x, 0, z):
            ch = "G"
        elif inside(brg, x, 0, z):
            ch = "B"
        row.append(ch)
    print(f"z{z:5.1f} " + "".join(f"{c:>4}" for c in row), flush=True)
print("DONE", flush=True)
