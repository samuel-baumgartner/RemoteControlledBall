import FreeCAD as App
p="/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/two_shields.FCStd"
doc=App.openDocument(p)
for name in ("GCncShield1","GCncShield2"):
    obj=doc.getObject(name)
    s=obj.Shape.copy(); s.Placement=obj.getGlobalPlacement()*obj.Placement.inverse()*s.Placement
    b=s.BoundBox
    print(f"{name} vol {s.Volume:.1f} {b.XLength:.2f}x{b.YLength:.2f}x{b.ZLength:.2f} z {b.ZMin:.2f}..{b.ZMax:.2f} {obj.Label}", flush=True)
