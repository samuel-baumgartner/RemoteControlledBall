"""Section the upper arm and the shoulder head the belt has to hide inside."""
import FreeCAD as App

doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
V = App.Vector

def world(name):
    obj = doc.getObject(name)
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape

arm = world("GArmR")
ext = world("GSideExtR")
elbow = world("GElbowR")
print("arm", round(arm.Volume, 1), len(arm.Solids),
      [round(v, 1) for v in (arm.BoundBox.XMin, arm.BoundBox.XMax, arm.BoundBox.YMin, arm.BoundBox.YMax, arm.BoundBox.ZMin, arm.BoundBox.ZMax)], flush=True)
print("ext", round(ext.Volume, 1),
      [round(v, 1) for v in (ext.BoundBox.XMin, ext.BoundBox.XMax, ext.BoundBox.YMin, ext.BoundBox.YMax, ext.BoundBox.ZMin, ext.BoundBox.ZMax)], flush=True)
print("elbow solids", len(elbow.Solids), flush=True)
for i, solid in enumerate(elbow.Solids):
    b = solid.BoundBox
    print(f"  {i} {solid.Volume:.0f} X {b.XMin:.1f}..{b.XMax:.1f} Y {b.YMin:.1f}..{b.YMax:.1f} Z {b.ZMin:.1f}..{b.ZMax:.1f}", flush=True)

def row(shape, x, ys, zs):
    print(f"x={x}", flush=True)
    print("    " + "".join(f"{y:4d}" for y in ys), flush=True)
    for z in zs:
        chars = []
        for y in ys:
            chars.append("#" if shape.isInside(V(x, y, z), 0.15, True) else ".")
        print(f"{z:4d} " + " ".join(chars), flush=True)

ys = list(range(-6, 30, 3))
zs = list(range(6, -54, -6))
print("ARM", flush=True)
for x in (100, 104, 108):
    row(arm, x, ys, zs)
print("EXT radius along x", flush=True)
for x in (98, 100, 102, 104, 106, 108, 110, 112):
    hits = []
    for r in (0, 1.2, 2, 3, 4, 5, 7):
        hits.append("#" if ext.isInside(V(x, 0, r), 0.1, True) else ".")
    print(x, "".join(hits), flush=True)
print("DONE", flush=True)
