"""Which faces of each motor have frame or a lid behind them."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/motor_faces.txt"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def overlap(a, b):
    if a.Volume < 1 or b.Volume < 1:
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def slab(box, axis, sign, gap, depth):
    x0, x1, y0, y1, z0, z1 = box.XMin, box.XMax, box.YMin, box.YMax, box.ZMin, box.ZMax
    if axis == "x":
        if sign > 0:
            x0, x1 = box.XMax + gap, box.XMax + gap + depth
        else:
            x0, x1 = box.XMin - gap - depth, box.XMin - gap
    elif axis == "y":
        if sign > 0:
            y0, y1 = box.YMax + gap, box.YMax + gap + depth
        else:
            y0, y1 = box.YMin - gap - depth, box.YMin - gap
    else:
        if sign > 0:
            z0, z1 = box.ZMax + gap, box.ZMax + gap + depth
        else:
            z0, z1 = box.ZMin - gap - depth, box.ZMin - gap
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


doc = App.openDocument(PATH)
frame = world(doc.getObject("PendulumFrame"))
lids = {}
for name in ("GArmLidR", "GArmLidL", "BatteryCase"):
    obj = doc.getObject(name)
    if obj is not None:
        lids[name] = world(obj)
lines = []
pairs = (
    ("MainMotor", "MainMotorBody", None),
    ("WSMotor", "WSMotorBody", "BatteryCase"),
    ("SideMotorR", "SideMotorRBody", "GArmLidR"),
    ("SideMotorL", "SideMotorLBody", "GArmLidL"),
)
for motor_name, body_name, lid_name in pairs:
    body = world(doc.getObject(body_name))
    box = body.BoundBox
    area = {
        "x": box.YLength * box.ZLength,
        "y": box.XLength * box.ZLength,
        "z": box.XLength * box.YLength,
    }
    lines.append(
        f"{motor_name} body {body.Volume:.0f} "
        f"{box.XLength:.1f} x {box.YLength:.1f} x {box.ZLength:.1f}"
    )
    near = Part.makeBox(box.XLength + 30, box.YLength + 30, box.ZLength + 30, V(box.XMin - 15, box.YMin - 15, box.ZMin - 15))
    local = frame.common(near)
    lid = lids.get(lid_name)
    for axis in "xyz":
        for sign in (1, -1):
            probe = slab(box, axis, sign, 0.3, 2.5)
            frame_vol = overlap(probe, local)
            lid_vol = overlap(probe, lid) if lid is not None else 0.0
            cover = (frame_vol + lid_vol) / max(area[axis], 1) 
            lines.append(
                f"  {axis}{sign:+d} frame {frame_vol:.0f} lid {lid_vol:.0f} "
                f"cover {cover:.2f} mm over {area[axis]:.0f} mm2"
            )
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
