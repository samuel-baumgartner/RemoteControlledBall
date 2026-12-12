"""Where the inboard belt and the 15 mm journal can sit. Read only."""
import FreeCAD as App

DOC = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
doc = App.openDocument(DOC)
V = App.Vector

def world(name):
    o = doc.getObject(name)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

parts = {
    "shell": world("ShellRightJ"),
    "cap": world("CapR"),
    "gear": world("GArmGearR"),
    "ext": world("GSideExtR"),
    "arm": world("GArmR"),
    "frame": world("PendulumFrame"),
    "bearing": world("PoleBearingR"),
    "adapter": world("GPoleAdapterR"),
    "spacer": world("GOutputSpacerR"),
    "side": world("SideMotorR"),
    "elbow": world("GElbowR"),
}
# tag a point
order = ("shell", "cap", "gear", "ext", "arm", "frame", "bearing", "adapter", "spacer", "side", "elbow")

def tag(x, y, z):
    p = V(x, y, z)
    hits = [n for n in order if parts[n].isInside(p, 0.05, True)]
    return ",".join(hits) if hits else "."

print("--- axis ---", flush=True)
for x in range(50, 116, 2):
    print(f"x={x:6.1f} r0 {tag(x,0,0):20} r2 {tag(x,0,2):16} r6 {tag(x,0,6):16} r7.4 {tag(x,0,7.4)}", flush=True)

print("--- belt plane candidates, motor (y22,z3) to axis ---", flush=True)
for x in (52, 56, 58, 60, 62, 64, 68, 72, 76, 80):
    row = []
    for t in (0, 0.25, 0.5, 0.75, 1):
        y = 22 * (1 - t)
        z = 3 * (1 - t)
        row.append(f"{t:.2f}:{tag(x,y,z)}")
    print(f"x={x}", " ".join(row), flush=True)

print("--- shell hole ---", flush=True)
for x in (89, 90, 92, 93.5, 94.2, 95, 96, 97):
    for r in (7.4, 7.6, 8.3, 8.6, 11.8, 12.05):
        print(f"  ({x},{r}) {'SOLID' if parts['shell'].isInside(V(x,0,r),0.02,True) else 'air'}", flush=True)

print("--- ext radii ---", flush=True)
for x in (78, 82, 86, 88, 90, 94, 98, 102, 106, 110, 112):
    rs = []
    for r in (0, 1, 2, 3, 4, 4.8):
        if parts["ext"].isInside(V(x, 0, r), 0.04, True):
            rs.append(str(r))
    print(f"x={x} ext solid r {rs}", flush=True)

print("--- arm on axis ---", flush=True)
for x in (98, 100, 102, 105, 108, 110):
    rs = [str(r) for r in (0, 2, 4, 6, 8) if parts["arm"].isInside(V(x, 0, r), 0.05, True)]
    print(f"x={x} arm r {rs}", flush=True)

print("DONE", flush=True)
