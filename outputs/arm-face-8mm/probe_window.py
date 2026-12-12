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

def who(p):
    x, y, z = p
    v = V(x, y, z)
    hits = []
    for t, s in parts:
        bb = s.BoundBox
        if not (bb.XMin-0.4 <= x <= bb.XMax+0.4 and bb.YMin-0.4 <= y <= bb.YMax+0.4 and bb.ZMin-0.4 <= z <= bb.ZMax+0.4):
            continue
        if s.isInside(v, 0.04, True):
            hits.append(t)
    return "".join(hits) if hits else "."

pts = [(63.2,22,5.6),(56,22,6),(52,22,6),(52,34,6),(52,46,6),(64,46,6),(74,46,6),(80,46,6),(83,46,6),(86,46,6),(86,30,5),(86,16,4),(86,6.3,3.2)]
print("path", flush=True)
for p in pts:
    print(f"  {p} {who(p)}", flush=True)
print("outer run z variants at y=46", flush=True)
for z in (4, 6, 8):
    print(f"z{z} " + " ".join(f"{x}:{who((x,46,z))}" for x in (78, 80, 82, 83, 84, 86)), flush=True)
print("DONE", flush=True)
