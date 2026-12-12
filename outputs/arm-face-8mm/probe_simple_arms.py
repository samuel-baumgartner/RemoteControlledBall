import FreeCAD as App

doc = App.openDocument(
    "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/simple_elbow.FCStd"
)
for name in ("GArmR", "GArmL", "GArmLinkR", "GArmLinkL", "HousingR", "HousingL", "GElbowR", "GElbowL"):
    obj = doc.getObject(name)
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement()
    box = shape.BoundBox
    print(
        f"{name} vol {obj.Shape.Volume:.0f} solids {len(obj.Shape.Solids)} "
        f"x {box.XMin:.0f}..{box.XMax:.0f} y {box.YMin:.0f}..{box.YMax:.0f} "
        f"z {box.ZMin:.0f}..{box.ZMax:.0f}",
        flush=True,
    )
