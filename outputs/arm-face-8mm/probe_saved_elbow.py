"""Check the elbow sidecar before it replaces the live file."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/elbow_dof.FCStd"
doc = App.openDocument(PATH)
lines = []
for name in ("GArmR", "GArmL", "GArmLinkR", "GArmLinkL", "GBallRingR", "GBallRingL"):
    obj = doc.getObject(name)
    shape = obj.Shape
    lines.append(f"{name} vol {shape.Volume:.0f} solids {len(shape.Solids)}")
for name in ("GCncShield1", "GCncShield2"):
    box = doc.getObject(name).Shape.BoundBox
    lines.append(
        f"{name} {box.XLength:.1f} x {box.YLength:.1f} x {box.ZLength:.1f} z {box.ZMin:.1f}"
    )
for name in ("GHandClipR", "GHandGateR", "GHandMassR"):
    lines.append(f"{name} present {doc.getObject(name) is not None}")
# The left arm should be the mirror, so its X span is negated.
right = doc.getObject("GArmR").Shape.BoundBox
left = doc.getObject("GArmL").Shape.BoundBox
lines.append(f"armR x {right.XMin:.1f}..{right.XMax:.1f}")
lines.append(f"armL x {left.XMin:.1f}..{left.XMax:.1f}")
text = "\n".join(lines) + "\n"
open("/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/saved_elbow.txt", "w").write(text)
print(text, flush=True)
