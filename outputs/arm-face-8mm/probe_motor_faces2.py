"""Face backing from the placed motor compounds, plus a mid-body slice of the frame."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/motor_faces2.txt"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def overlap(a, b):
    if a is None or b.Volume < 1 or a.Volume < 1:
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def slab(box, axis, sign, gap, depth):
    x0, x1 = box.XMin, box.XMax
    y0, y1 = box.YMin, box.YMax
    z0, z1 = box.ZMin, box.ZMax
    if axis == "x":
        x0, x1 = (box.XMax + gap, box.XMax + gap + depth) if sign > 0 else (box.XMin - gap - depth, box.XMin - gap)
    elif axis == "y":
        y0, y1 = (box.YMax + gap, box.YMax + gap + depth) if sign > 0 else (box.YMin - gap - depth, box.YMin - gap)
    else:
        z0, z1 = (box.ZMax + gap, box.ZMax + gap + depth) if sign > 0 else (box.ZMin - gap - depth, box.ZMin - gap)
    return Part.makeBox(max(x1 - x0, 0.1), max(y1 - y0, 0.1), max(z1 - z0, 0.1), V(x0, y0, z0))


doc = App.openDocument(PATH)
frame = world(doc.getObject("PendulumFrame"))
lines = []
for name in ("MainMotor", "WSMotor", "SideMotorR", "SideMotorL"):
    motor = world(doc.getObject(name))
    body = max(motor.Solids, key=lambda s: s.Volume)
    box = body.BoundBox
    lines.append(
        f"{name} body {body.Volume:.0f} "
        f"x {box.XMin:.1f}..{box.XMax:.1f} y {box.YMin:.1f}..{box.YMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f} "
        f"solids {len(motor.Solids)}"
    )
    near = Part.makeBox(box.XLength + 24, box.YLength + 24, box.ZLength + 24, V(box.XMin - 12, box.YMin - 12, box.ZMin - 12))
    local = frame.common(near)
    area = {"x": box.YLength * box.ZLength, "y": box.XLength * box.ZLength, "z": box.XLength * box.YLength}
    for axis in "xyz":
        for sign in (1, -1):
            probe = slab(box, axis, sign, 0.4, 3.0)
            vol = overlap(probe, local)
            lines.append(f"  {axis}{sign:+d} {vol:.0f} cover {vol / max(area[axis], 1):.2f} mm")
    # One slice through the middle, so the pocket shape is visible as separate islands.
    if name == "SideMotorR":
        cut = Part.makeBox(2, 80, 80, V(25, -70, -70))
    elif name == "MainMotor":
        cut = Part.makeBox(80, 2, 80, V(-40, (box.YMin + box.YMax) / 2, -40))
    else:
        cut = Part.makeBox(80, 2, 80, V(-40, (box.YMin + box.YMax) / 2, box.ZMin - 20))
    section = local.common(cut)
    bits = [s for s in section.Solids if s.Volume > 2]
    lines.append(f"  slice pieces {len(bits)} vol {section.Volume:.0f}")
    for bit in bits:
        b = bit.BoundBox
        lines.append(
            f"    {bit.Volume:.0f} x {b.XMin:.1f}..{b.XMax:.1f} "
            f"y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}"
        )
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
