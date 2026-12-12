import FreeCAD as App
import Part
V = App.Vector
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

block_names = ["PendulumFrame","SideMotorR","MainMotor","GArmGearR","Battery",
               "GCncShield1","GCncShield2","GBoard_steck","GBoard_stepdown","WSMotor","GCoins",
               "ShellRightJ","GArmR"]
blocks = {n: world(n) for n in block_names}
print("loaded", flush=True)

def radius_of(shape):
    box=shape.BoundBox
    xs = (box.XMin, box.XMax); ys=(box.YMin, box.YMax); zs=(box.ZMin, box.ZMax)
    return max((x*x+y*y+z*z)**0.5 for x in xs for y in ys for z in zs)

cands = [
    ("A", (22, 56, 4, 46, -4, 38)),
    ("B", (24, 58, 8, 50, 0, 42)),
    ("C", (30, 64, -8, 34, 8, 50)),
    ("D", (18, 52, 12, 54, 6, 48)),
    ("E", (36, 70, 6, 48, -21, 21)),
    ("F", (10, 44, 16, 58, -21, 21)),
    ("G", (28, 62, -21, 21, 8, 50)),
]
for name, (x0,x1,y0,y1,z0,z1) in cands:
    box = Part.makeBox(x1-x0, y1-y0, z1-z0, V(x0,y0,z0))
    r = radius_of(box)
    hits = []
    for n, sh in blocks.items():
        if box.BoundBox.intersect(sh.BoundBox) is False and not box.BoundBox.intersect(sh.BoundBox):
            pass
        bb = box.BoundBox
        ob = sh.BoundBox
        sep = (bb.XMax < ob.XMin or bb.XMin > ob.XMax or bb.YMax < ob.YMin or bb.YMin > ob.YMax
               or bb.ZMax < ob.ZMin or bb.ZMin > ob.ZMax)
        if sep:
            continue
        vol = box.common(sh).Volume
        if vol > 1.0:
            hits.append(f"{n}:{vol:.0f}")
    print(f"{name} rmax {r:.1f} hits {hits or 'CLEAR'}", flush=True)
print("DONE", flush=True)
