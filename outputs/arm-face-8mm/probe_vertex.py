"""One vertex, before and after the object placement."""
import FreeCAD as App
import Part

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
doc = App.openDocument(PATH)
lines = []
for name in ("MainMotor", "WSMotor", "SideMotorR"):
    obj = doc.getObject(name)
    local = obj.Shape.Vertexes[0].Point
    shown = obj.Placement.multVec(local)
    got = Part.getShape(obj)
    gv = got.Vertexes[0].Point
    lines.append(
        f"{name} local {local.x:.1f},{local.y:.1f},{local.z:.1f} "
        f"placed {shown.x:.1f},{shown.y:.1f},{shown.z:.1f} "
        f"getShape {gv.x:.1f},{gv.y:.1f},{gv.z:.1f}"
    )
text = "\n".join(lines) + "\n"
open("/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/vertex.txt", "w").write(text)
print(text, flush=True)
