"""Plastic just outside each displayed motor body."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/shown_faces.txt"


def shown(obj):
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    return raw.transformGeometry(obj.getGlobalPlacement().toMatrix())


def overlap(a, b):
    if a is None or a.Volume < 1 or b.Volume < 1:
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def slab(box, axis, sign):
    gap, depth = 0.4, 3.0
    x0, x1, y0, y1, z0, z1 = box.XMin, box.XMax, box.YMin, box.YMax, box.ZMin, box.ZMax
    if axis == "x":
        x0, x1 = (box.XMax + gap, box.XMax + gap + depth) if sign > 0 else (box.XMin - gap - depth, box.XMin - gap)
    elif axis == "y":
        y0, y1 = (box.YMax + gap, box.YMax + gap + depth) if sign > 0 else (box.YMin - gap - depth, box.YMin - gap)
    else:
        z0, z1 = (box.ZMax + gap, box.ZMax + gap + depth) if sign > 0 else (box.ZMin - gap - depth, box.ZMin - gap)
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


doc = App.openDocument(PATH)
frame = shown(doc.getObject("PendulumFrame"))
lines = []
for motor_name, body_name, lid_name in (
    ("MainMotor", "MainMotorBody", None),
    ("WSMotor", "WSMotorBody", "BatteryCase"),
    ("SideMotorR", "SideMotorRBody", "GArmLidR"),
    ("SideMotorL", "SideMotorLBody", "GArmLidL"),
):
    body = shown(doc.getObject(body_name))
    parent = shown(doc.getObject(motor_name))
    box = body.BoundBox
    lines.append(
        f"{motor_name} body x {box.XMin:.1f}..{box.XMax:.1f} "
        f"y {box.YMin:.1f}..{box.YMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f} "
        f"inside parent {overlap(body, parent):.0f}"
    )
    near = Part.makeBox(box.XLength + 16, box.YLength + 16, box.ZLength + 16, V(box.XMin - 8, box.YMin - 8, box.ZMin - 8))
    local = frame.common(near)
    lid = shown(doc.getObject(lid_name)) if lid_name else None
    area = {"x": box.YLength * box.ZLength, "y": box.XLength * box.ZLength, "z": box.XLength * box.YLength}
    for axis in "xyz":
        for sign in (1, -1):
            probe = slab(box, axis, sign)
            fv = overlap(probe, local)
            lv = overlap(probe, lid) if lid else 0.0
            lines.append(f"  {axis}{sign:+d} frame {fv:.0f} lid {lv:.0f} cover {(fv + lv) / area[axis]:.2f}")
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
