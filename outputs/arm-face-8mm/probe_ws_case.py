"""Does the weight-shift cradle, not just the frame, hold that motor?"""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/ws_case.txt"


def shown(obj):
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    return raw.transformGeometry(obj.getGlobalPlacement().toMatrix())


def overlap(a, b):
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


doc = App.openDocument(PATH)
motor = shown(doc.getObject("WSMotor"))
frame = shown(doc.getObject("PendulumFrame"))
case = shown(doc.getObject("BatteryCase"))
box = motor.BoundBox
lines = [
    f"motor y {box.YMin:.1f}..{box.YMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f}",
    f"case y {case.BoundBox.YMin:.1f}..{case.BoundBox.YMax:.1f} z {case.BoundBox.ZMin:.1f}..{case.BoundBox.ZMax:.1f}",
    f"seated frame {overlap(motor, frame):.1f} case {overlap(motor, case):.1f}",
]
# The square body is the fat end. Keep the 42 mm of the motor nearest the case.
body = motor.common(Part.makeBox(50, 42, 50, V(-25, box.YMin - 1, box.ZMin - 1)))
if body.Volume < 1000:
    body = motor.common(Part.makeBox(50, 42, 50, V(-25, box.YMax - 41, box.ZMin - 1)))
b = body.BoundBox
lines.append(f"body chunk {body.Volume:.0f} y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}")
near = Part.makeBox(b.XLength + 16, b.YLength + 16, b.ZLength + 16, V(b.XMin - 8, b.YMin - 8, b.ZMin - 8))
holders = frame.common(near).fuse(case.common(near))
for axis, sign, a0, a1 in (
    ("x", 1, b.XMax + 0.4, b.XMax + 3.4),
    ("x", -1, b.XMin - 3.4, b.XMin - 0.4),
    ("y", 1, b.YMax + 0.4, b.YMax + 3.4),
    ("y", -1, b.YMin - 3.4, b.YMin - 0.4),
    ("z", 1, b.ZMax + 0.4, b.ZMax + 3.4),
    ("z", -1, b.ZMin - 3.4, b.ZMin - 0.4),
):
    x0, x1 = (a0, a1) if axis == "x" else (b.XMin, b.XMax)
    y0, y1 = (a0, a1) if axis == "y" else (b.YMin, b.YMax)
    z0, z1 = (a0, a1) if axis == "z" else (b.ZMin, b.ZMax)
    probe = Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))
    vol = overlap(probe, holders)
    area = {"x": b.YLength * b.ZLength, "y": b.XLength * b.ZLength, "z": b.XLength * b.YLength}[axis]
    lines.append(f"  {axis}{sign:+d} {vol:.0f} cover {vol / max(area, 1):.2f}")
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
