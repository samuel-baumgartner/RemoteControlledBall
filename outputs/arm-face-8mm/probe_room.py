"""Fast map of the right-hand axle and the parts around it."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
V = App.Vector


def world_box(obj):
    shape = obj.Shape
    box = shape.BoundBox
    # Placement can move the box. Use the global placement.
    gp = obj.getGlobalPlacement()
    if gp is None:
        return box
    corners = []
    for x in (box.XMin, box.XMax):
        for y in (box.YMin, box.YMax):
            for z in (box.ZMin, box.ZMax):
                corners.append(gp.multVec(V(x, y, z)))
    xs = [p.x for p in corners]
    ys = [p.y for p in corners]
    zs = [p.z for p in corners]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), shape.Volume


def main():
    doc = App.openDocument(PATH)
    print("OBJECTS", flush=True)
    for obj in doc.Objects:
        if not hasattr(obj, "Shape") or obj.Shape.isNull():
            continue
        try:
            x0, x1, y0, y1, z0, z1, vol = world_box(obj)
        except Exception:
            continue
        if vol < 1:
            continue
        # Right side or crossing the axle.
        if x1 < 5 and x0 > -5:
            continue
        if x1 < 20:
            continue
        print(
            f"{obj.Name:22} {vol:9.0f}  x {x0:7.1f}..{x1:6.1f}"
            f"  y {y0:7.1f}..{y1:6.1f}  z {z0:7.1f}..{z1:6.1f}",
            flush=True,
        )
    gear = doc.getObject("GArmGearR")
    shape = gear.Shape.copy()
    shape.Placement = gear.getGlobalPlacement() * gear.Placement.inverse() * shape.Placement
    print("GEAR samples", flush=True)
    for x in (70, 80, 90, 96):
        for r in (0, 1.3, 2.0, 3.2, 5, 8, 12):
            hit = shape.isInside(V(x, 0, r), 0.05, True)
            print(f"  x {x} r {r:4.1f} {'solid' if hit else 'air'}", flush=True)
    frame = doc.getObject("PendulumFrame")
    fshape = frame.Shape.copy()
    fshape.Placement = frame.getGlobalPlacement() * frame.Placement.inverse() * fshape.Placement
    print("FRAME samples", flush=True)
    for x in (58, 62, 66, 72, 80):
        for r in (0, 1.3, 3.2, 6, 8):
            hit = fshape.isInside(V(x, 0, r), 0.05, True)
            print(f"  x {x} r {r:4.1f} {'solid' if hit else 'air'}", flush=True)
    App.closeDocument(doc.Name)


main()
