"""How the pendulum frame actually retains each motor."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/motor_hold.txt"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def overlap(a, b):
    if a is None or b is None or a.Volume < 1 or b.Volume < 1:
        return 0.0
    ba, bb = a.BoundBox, b.BoundBox
    if ba.XMax < bb.XMin or ba.XMin > bb.XMax or ba.YMax < bb.YMin or ba.YMin > bb.YMax or ba.ZMax < bb.ZMin or ba.ZMin > bb.ZMax:
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


doc = App.openDocument(PATH)
lines = []
names = []
for obj in doc.Objects:
    label = obj.Name + " " + getattr(obj, "Label", "")
    if any(k in label for k in ("Motor", "Lid", "Frame", "Cradle", "Case", "Keeper", "Battery")):
        if hasattr(obj, "Shape") and obj.Shape.Volume > 1:
            names.append(obj.Name)
lines.append("parts " + " ".join(names))

frame = world(doc.getObject("PendulumFrame"))
lines.append(f"frame vol {frame.Volume:.0f} solids {len(frame.Solids)}")
motors = [n for n in ("MainMotor", "WSMotor", "SideMotorR", "SideMotorL") if doc.getObject(n)]
holders = {
    "MainMotor": ["PendulumFrame"],
    "WSMotor": ["PendulumFrame", "BatteryCase"],
    "SideMotorR": ["PendulumFrame", "GArmLidR"],
    "SideMotorL": ["PendulumFrame", "GArmLidL"],
}
axes = (V(1, 0, 0), V(-1, 0, 0), V(0, 1, 0), V(0, -1, 0), V(0, 0, 1), V(0, 0, -1))
for name in motors:
    motor = world(doc.getObject(name))
    box = motor.BoundBox
    lines.append(
        f"{name} vol {motor.Volume:.0f} "
        f"x {box.XMin:.1f}..{box.XMax:.1f} y {box.YMin:.1f}..{box.YMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f}"
    )
    pieces = []
    for holder_name in holders.get(name, ["PendulumFrame"]):
        obj = doc.getObject(holder_name)
        if obj is None:
            lines.append(f"  missing {holder_name}")
            continue
        piece = world(obj)
        pad = Part.makeBox(
            box.XLength + 40, box.YLength + 40, box.ZLength + 40,
            V(box.XMin - 20, box.YMin - 20, box.ZMin - 20),
        )
        piece = piece.common(pad)
        pieces.append(piece)
    holder = pieces[0] if len(pieces) == 1 else Part.makeCompound(pieces)
    lines.append(f"  nearby frame {holder.Volume:.0f}")
    lines.append(f"  seated {overlap(motor, holder):.1f}")
    for axis in axes:
        blocked = []
        for dist in (1.5, 4.0, 12.0):
            moved = motor.copy()
            moved.translate(axis * dist)
            blocked.append(f"{dist:.0f}:{overlap(moved, holder):.0f}")
        lines.append(f"  pull {axis.x:+.0f}{axis.y:+.0f}{axis.z:+.0f} " + " ".join(blocked))
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
