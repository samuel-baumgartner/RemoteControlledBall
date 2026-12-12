"""Name the two sticks that leave the right elbow."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    doc = App.openDocument(PATH)
    for name in ("GArmLinkR", "GElbowR", "GArmR", "GSideExtR", "GHandClipR", "GHandMassR"):
        obj = doc.getObject(name)
        if obj is None:
            print("missing", name, flush=True)
            continue
        shape = world(obj)
        print(f"\n{name} solids {len(shape.Solids)} vol {shape.Volume:.0f}", flush=True)
        for index, solid in enumerate(shape.Solids):
            if solid.Volume < 5:
                continue
            box = solid.BoundBox
            center = solid.CenterOfMass
            span = max(box.XLength, box.YLength, box.ZLength)
            print(
                f"  {index:02d} vol {solid.Volume:7.0f} span {span:6.1f}"
                f"  com ({center.x:6.1f},{center.y:6.1f},{center.z:6.1f})"
                f"  x {box.XMin:6.1f}..{box.XMax:6.1f}"
                f"  y {box.YMin:6.1f}..{box.YMax:6.1f}"
                f"  z {box.ZMin:6.1f}..{box.ZMax:6.1f}",
                flush=True,
            )


main()
