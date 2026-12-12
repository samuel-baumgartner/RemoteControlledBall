"""Bboxes for the elbow solids and the gear hub."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
doc = App.openDocument(PATH)

def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape

elbow = world(doc.getObject("GElbowR"))
print("ELBOW", flush=True)
for solid in elbow.Solids:
    b = solid.BoundBox
    c = solid.CenterOfMass
    print(
        f"vol {solid.Volume:8.0f}  x {b.XMin:6.1f}..{b.XMax:6.1f}"
        f"  y {b.YMin:6.1f}..{b.YMax:6.1f}  z {b.ZMin:6.1f}..{b.ZMax:6.1f}"
        f"  c {c.x:6.1f} {c.y:6.1f} {c.z:6.1f}",
        flush=True,
    )
gear = world(doc.getObject("GArmGearR"))
b = gear.BoundBox
print(f"GEAR x {b.XMin:.1f}..{b.XMax:.1f} y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f} solids {len(gear.Solids)}", flush=True)
frame = world(doc.getObject("PendulumFrame"))
print(f"FRAME solids {len(frame.Solids)} vol {frame.Volume:.0f}", flush=True)
ext = world(doc.getObject("GSideExtR"))
print(f"EXT solids {len(ext.Solids)} x {ext.BoundBox.XMin:.1f}..{ext.BoundBox.XMax:.1f}", flush=True)
App.closeDocument(doc.Name)
