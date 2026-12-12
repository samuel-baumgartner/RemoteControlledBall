print("SCRIPT_START", flush=True)
import json
from pathlib import Path
import FreeCAD as App
import MeshPart
root = Path("/home/cybersaemi/projects/RemoteControlledBall")
src = root / "Ball_v8_armface8.FCStd"
out = root / "outputs/arm-face-8mm/print_checks"
out.mkdir(parents=True, exist_ok=True)
manifest = json.loads((root / "CAD/revision_integral_v8/candidate/print_checks/manifest.json").read_text())
entries = {q["part"]: q for q in manifest["parts"]}
names = ["GArmGearR", "GArmGearL", "GArmPinionR", "GArmPinionL", "PendulumFrame"]
doc = App.openDocument(str(src))
for name in names:
    obj = doc.getObject(name)
    entry = entries[name]
    mesh = MeshPart.meshFromShape(Shape=obj.Shape, LinearDeflection=0.025, AngularDeflection=0.12, Relative=False)
    up = App.Vector(*entry["orientation_up"])
    mesh.transform(App.Placement(App.Vector(), App.Rotation(up, App.Vector(0, 0, 1))).toMatrix())
    bb = mesh.BoundBox
    mesh.translate(-bb.XMin, -bb.YMin, -bb.ZMin)
    target = out / entry["file"]
    mesh.write(str(target))
    print("WROTE", target, "volume", round(obj.Shape.Volume, 1), flush=True)
print("EXPORT_DONE", flush=True)
