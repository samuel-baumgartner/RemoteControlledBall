"""Stator walls, what a 4 mm pull actually hits, and whether the lids can lift off."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/retain.txt"
LINES = []


def say(text):
    LINES.append(text)
    print(text, flush=True)


def shown(obj):
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    return raw.transformGeometry(obj.getGlobalPlacement().toMatrix())


def box(xa, xb, ya, yb, za, zb):
    return Part.makeBox(xb - xa, yb - ya, zb - za, V(xa, ya, za))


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


def bb(shape):
    b = shape.BoundBox
    return f"x {b.XMin:.1f}..{b.XMax:.1f} y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f} vol {shape.Volume:.0f}"


def stator(motor, axis, step=2.0):
    """The longest run of fat slices. Returns (lo, hi) along axis 0/1/2."""
    b = motor.BoundBox
    limits = [(b.XMin, b.XMax), (b.YMin, b.YMax), (b.ZMin, b.ZMax)][axis]
    best = (0.0, limits[0], limits[0])
    run_vol = 0.0
    run_lo = None
    cursor = limits[0]
    while cursor < limits[1] - 0.1:
        hi = min(cursor + step, limits[1])
        spans = [limits, limits, limits]
        spans[axis] = (cursor - 0.2, hi + 0.2)
        slab = box(spans[0][0], spans[0][1], spans[1][0], spans[1][1], spans[2][0], spans[2][1])
        vol = overlap(motor, slab)
        if vol > 1200:
            if run_lo is None:
                run_lo = cursor
                run_vol = 0.0
            run_vol += vol
        elif run_lo is not None:
            if run_vol > best[0]:
                best = (run_vol, run_lo, cursor)
            run_lo = None
        cursor = hi
    if run_lo is not None and run_vol > best[0]:
        best = (run_vol, run_lo, limits[1])
    return best


def face_cover(body, holder):
    b = body.BoundBox
    area = {
        "x+": (b.YMax - b.YMin) * (b.ZMax - b.ZMin),
        "x-": (b.YMax - b.YMin) * (b.ZMax - b.ZMin),
        "y+": (b.XMax - b.XMin) * (b.ZMax - b.ZMin),
        "y-": (b.XMax - b.XMin) * (b.ZMax - b.ZMin),
        "z+": (b.XMax - b.XMin) * (b.YMax - b.YMin),
        "z-": (b.XMax - b.XMin) * (b.YMax - b.YMin),
    }
    slabs = {
        "x+": box(b.XMax + 0.3, b.XMax + 3.3, b.YMin, b.YMax, b.ZMin, b.ZMax),
        "x-": box(b.XMin - 3.3, b.XMin - 0.3, b.YMin, b.YMax, b.ZMin, b.ZMax),
        "y+": box(b.XMin, b.XMax, b.YMax + 0.3, b.YMax + 3.3, b.ZMin, b.ZMax),
        "y-": box(b.XMin, b.XMax, b.YMin - 3.3, b.YMin - 0.3, b.ZMin, b.ZMax),
        "z+": box(b.XMin, b.XMax, b.YMin, b.YMax, b.ZMax + 0.3, b.ZMax + 3.3),
        "z-": box(b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin - 3.3, b.ZMin - 0.3),
    }
    out = []
    for name, slab in slabs.items():
        vol = overlap(holder, slab)
        out.append(f"{name} {vol / area[name]:.2f}mm")
    return " ".join(out)


doc = App.openDocument(PATH)
frame = shown(doc.getObject("PendulumFrame"))
case = shown(doc.getObject("BatteryCase"))
say("frame " + bb(frame))
say("case " + bb(case))

jobs = [
    ("MainMotor", frame, 0),
    ("WSMotor", frame.fuse(case), 1),
    ("SideMotorR", frame, 0),
    ("SideMotorL", frame, 0),
]
for name, holder, axis in jobs:
    motor = shown(doc.getObject(name))
    vol, lo, hi = stator(motor, axis)
    say(f"{name} stator axis {axis} {lo:.1f}..{hi:.1f} fat {vol:.0f}")
    spans = [motor.BoundBox.XMin - 1, motor.BoundBox.XMax + 1,
             motor.BoundBox.YMin - 1, motor.BoundBox.YMax + 1,
             motor.BoundBox.ZMin - 1, motor.BoundBox.ZMax + 1]
    spans[axis * 2] = lo
    spans[axis * 2 + 1] = hi
    body = motor.common(box(*spans))
    say(f"  body {bb(body)}")
    near = holder.common(box(body.BoundBox.XMin - 8, body.BoundBox.XMax + 8,
                             body.BoundBox.YMin - 8, body.BoundBox.YMax + 8,
                             body.BoundBox.ZMin - 8, body.BoundBox.ZMax + 8))
    say("  cover " + face_cover(body, near))
    for direction in (V(1, 0, 0), V(-1, 0, 0), V(0, 1, 0), V(0, -1, 0), V(0, 0, 1), V(0, 0, -1)):
        moved = body.copy()
        moved.translate(direction * 3)
        hit = moved.common(near) if overlap(moved, near) > 1 else None
        if hit is None or hit.Volume < 1:
            say(f"  pull {direction.x:+.0f}{direction.y:+.0f}{direction.z:+.0f} 0")
        else:
            say(f"  pull {direction.x:+.0f}{direction.y:+.0f}{direction.z:+.0f} {hit.Volume:.0f} {bb(hit)}")

for name in ("GArmLidR", "GArmLidL"):
    lid = shown(doc.getObject(name))
    motor_name = "SideMotorR" if name.endswith("R") else "SideMotorL"
    motor = shown(doc.getObject(motor_name))
    say(f"{name} {bb(lid)} solids {len(lid.Solids)} on motor {overlap(lid, motor):.0f}")
    for direction, label in ((V(0, 0, 1), "up"), (V(1, 0, 0), "+x"), (V(-1, 0, 0), "-x")):
        vals = []
        for dist in (15, 40):
            moved = lid.copy()
            moved.translate(direction * dist)
            vals.append(f"{dist}:{overlap(moved, frame):.0f}")
        say(f"  lid {label} " + " ".join(vals))

text = "\n".join(LINES) + "\n"
open(OUT, "w").write(text)
