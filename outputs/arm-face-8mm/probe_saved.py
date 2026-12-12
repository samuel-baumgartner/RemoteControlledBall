"""Read-only check that the clip save is the one that passed."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    doc = App.openDocument(PATH)
    for name in (
        "GArmR", "GArmLinkR", "GSideExtR", "GHandClipR", "GHandGateR",
        "GElbowR", "ShellRightJ", "GCncShield1", "GCncShield2",
    ):
        obj = doc.getObject(name)
        vol = obj.Shape.Volume if obj else 0
        print(f"{name} {vol:.0f}  {obj.Label if obj else 'MISSING'}", flush=True)
    link = world(doc.getObject("GArmLinkR"))
    print("link solids", flush=True)
    for solid in link.Solids:
        if solid.Volume < 2:
            continue
        b = solid.BoundBox
        print(
            f"  {solid.Volume:8.0f}  x {b.XMin:6.1f}..{b.XMax:6.1f}"
            f"  y {b.YMin:6.1f}..{b.YMax:6.1f}  z {b.ZMin:6.1f}..{b.ZMax:6.1f}",
            flush=True,
        )
    App.closeDocument(doc.Name)


main()
