"""Material directly outside each large motor face, and a 2 mm pull along that face."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/faces.txt"
LINES = []


def say(text):
    LINES.append(text)
    print(text, flush=True)


def shown(obj):
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    return raw.transformGeometry(obj.getGlobalPlacement().toMatrix())


def overlap(a, b):
    if a.Volume < 1 or b.Volume < 1:
        return 0.0
    ba, bb = a.BoundBox, b.BoundBox
    if ba.XMax < bb.XMin or ba.XMin > bb.XMax or ba.YMax < bb.YMin or ba.YMin > bb.YMax or ba.ZMax < bb.ZMin or ba.ZMin > bb.ZMax:
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def flat_faces(shape):
    found = []
    for face in shape.Faces:
        if face.Area < 500:
            continue
        samples = [face.normalAt(u, v) for u, v in ((0.2, 0.2), (0.5, 0.5), (0.8, 0.8))]
        if any(n.Length < 0.5 for n in samples):
            continue
        samples = [n.normalize() for n in samples]
        if min(samples[0].dot(n) for n in samples[1:]) < 0.98:
            continue
        found.append((face.Area, samples[1], face.CenterOfMass, face))
    found.sort(key=lambda item: -item[0])
    return found[:8]


doc = App.openDocument(PATH)
frame = shown(doc.getObject("PendulumFrame"))
case = shown(doc.getObject("BatteryCase"))
holders = {
    "MainMotor": frame,
    "WSMotor": frame.fuse(case),
    "SideMotorR": frame,
    "SideMotorL": frame,
}
for name, holder in holders.items():
    motor = shown(doc.getObject(name))
    pad = motor.BoundBox
    near = holder.common(Part.makeBox(
        pad.XLength + 24, pad.YLength + 24, pad.ZLength + 24,
        V(pad.XMin - 12, pad.YMin - 12, pad.ZMin - 12)))
    say(f"{name} vol {motor.Volume:.0f} near {near.Volume:.0f}")
    for area, normal, center, face in flat_faces(motor):
        slab = face.extrude(normal * 2.4)
        slab.translate(normal * 0.4)
        cover = overlap(slab, near) / area
        moved = motor.copy()
        moved.translate(normal * 2.0)
        hit = overlap(moved, near)
        say(
            f"  {area:.0f} n {normal.x:+.2f} {normal.y:+.2f} {normal.z:+.2f} "
            f"c {center.x:.1f} {center.y:.1f} {center.z:.1f} wall {cover:.2f} pull {hit:.0f}"
        )

open(OUT, "w").write("\n".join(LINES) + "\n")
