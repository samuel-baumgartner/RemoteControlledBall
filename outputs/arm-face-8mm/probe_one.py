import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/one_forearm.FCStd"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


doc = App.openDocument(PATH)
for name in ("GArmLinkR", "GArmLinkL"):
    shape = world(doc.getObject(name))
    print(name, flush=True)
    for solid in shape.Solids:
        if solid.Volume < 400:
            continue
        box = solid.BoundBox
        print(
            f"  {solid.Volume:.0f} x {box.XMin:.1f}..{box.XMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f}",
            flush=True,
        )
