"""Which way each motor can enter the pendulum, and where the main latch is."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/insert.txt"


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


doc = App.openDocument(PATH)
frame = shown(doc.getObject("PendulumFrame"))
case = shown(doc.getObject("BatteryCase"))
hooks = shown(doc.getObject("GMainLatchHooks"))
lines = []
hb = hooks.BoundBox
lines.append(
    f"hooks {hooks.Volume:.0f} x {hb.XMin:.1f}..{hb.XMax:.1f} "
    f"y {hb.YMin:.1f}..{hb.YMax:.1f} z {hb.ZMin:.1f}..{hb.ZMax:.1f} "
    f"in frame {overlap(hooks, frame):.0f}"
)
holders = {
    "MainMotor": frame,
    "WSMotor": frame.fuse(case),
    "SideMotorR": frame,
    "SideMotorL": frame,
}
axes = {
    "MainMotor": (V(1, 0, 0), V(-1, 0, 0), V(0, 1, 0), V(0, -1, 0), V(0, 0, 1), V(0, 0, -1)),
    "WSMotor": (V(0, 1, 0), V(0, -1, 0), V(0, 0, -1), V(1, 0, 0)),
    "SideMotorR": (V(1, 0, 0), V(0, 0, 1)),
    "SideMotorL": (V(-1, 0, 0), V(0, 0, 1)),
}
for name, dirs in axes.items():
    motor = shown(doc.getObject(name))
    holder = holders[name]
    lines.append(name)
    for axis in dirs:
        vals = []
        for dist in (0, 8, 20, 40):
            moved = motor.copy()
            moved.translate(axis * dist)
            vals.append(f"{dist}:{overlap(moved, holder):.0f}")
        lines.append(f"  {axis.x:+.0f}{axis.y:+.0f}{axis.z:+.0f} " + " ".join(vals))
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
