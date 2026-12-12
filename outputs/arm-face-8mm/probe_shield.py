"""Current CNC shields versus the v2 board size."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


doc = App.openDocument(PATH)
for name in ("GCncShield1", "GCncShield2", "GBoard_cnc"):
    obj = doc.getObject(name)
    if obj is None:
        print(name, "MISSING", flush=True)
        continue
    shape = world(obj)
    box = shape.BoundBox
    print(
        f"{name} vol {shape.Volume:.1f} solids {len(shape.Solids)} "
        f"x {box.XMin:.2f}..{box.XMax:.2f} ({box.XLength:.2f}) "
        f"y {box.YMin:.2f}..{box.YMax:.2f} ({box.YLength:.2f}) "
        f"z {box.ZMin:.2f}..{box.ZMax:.2f} ({box.ZLength:.2f}) "
        f"{obj.Label}",
        flush=True,
    )
