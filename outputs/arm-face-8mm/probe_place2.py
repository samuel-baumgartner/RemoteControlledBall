"""Which transform matches the geometry the document actually shows."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/place2.txt"
doc = App.openDocument(PATH)
lines = []
pend = doc.getObject("Pendulum")
if pend is not None:
    b = pend.Placement.Base
    lines.append(f"Pendulum group {b.x:.2f},{b.y:.2f},{b.z:.2f} rot {pend.Placement.Rotation.Angle:.3f}")
for name in ("PendulumFrame", "MainMotor", "WSMotor", "GArmR", "ShellRightJ", "BatteryCase"):
    obj = doc.getObject(name)
    sp = obj.Shape.Placement
    lines.append(
        f"{name} shapePlace {sp.Base.x:.1f},{sp.Base.y:.1f},{sp.Base.z:.1f} "
        f"objPlace {obj.Placement.Base.x:.1f},{obj.Placement.Base.y:.1f},{obj.Placement.Base.z:.1f}"
    )
    moved = obj.Shape.copy()
    moved.transformShape(obj.getGlobalPlacement().toMatrix())
    box = moved.BoundBox
    lines.append(
        f"  placed x {box.XMin:.1f}..{box.XMax:.1f} y {box.YMin:.1f}..{box.YMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f}"
    )
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
