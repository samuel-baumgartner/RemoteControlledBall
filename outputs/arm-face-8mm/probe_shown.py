"""Walls around each motor where the document actually displays it."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/shown.txt"


def shown(obj):
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    return raw.transformGeometry(obj.getGlobalPlacement().toMatrix())


def overlap(a, b):
    if a.Volume < 1 or b.Volume < 1:
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


doc = App.openDocument(PATH)
frame = shown(doc.getObject("PendulumFrame"))
lines = []
for name in ("MainMotor", "WSMotor", "SideMotorR", "SideMotorL"):
    motor = shown(doc.getObject(name))
    box = motor.BoundBox
    lines.append(
        f"{name} x {box.XMin:.1f}..{box.XMax:.1f} y {box.YMin:.1f}..{box.YMax:.1f} "
        f"z {box.ZMin:.1f}..{box.ZMax:.1f} seated {overlap(motor, frame):.1f}"
    )
    near = Part.makeBox(
        box.XLength + 20, box.YLength + 20, box.ZLength + 20,
        V(box.XMin - 10, box.YMin - 10, box.ZMin - 10),
    )
    local = frame.common(near)
    lines.append(f"  nearby {local.Volume:.0f}")
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
