import FreeCAD as App
p="/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/shield.FCStd"
doc=App.openDocument(p)
obj=doc.getObject("GCncShield1")
s=obj.Shape.copy(); s.Placement=obj.getGlobalPlacement()*obj.Placement.inverse()*s.Placement
b=s.BoundBox
print(f"vol {s.Volume:.1f} {b.XLength:.2f} x {b.YLength:.2f} x {b.ZLength:.2f} z {b.ZMin:.2f}..{b.ZMax:.2f} {obj.Label}", flush=True)
print("shield2", doc.getObject("GCncShield2"), flush=True)
