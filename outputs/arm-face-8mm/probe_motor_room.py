"""Where the motors, lids, cradle and shells sit, and how much room is outside each face."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/motor_room.txt"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def boxline(name, shape):
    b = shape.BoundBox
    return (
        f"{name} vol {shape.Volume:.0f} "
        f"x {b.XMin:.1f}..{b.XMax:.1f} y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}"
    )


doc = App.openDocument(PATH)
want = (
    "MainMotorBody", "MainMotorBoss", "MainMotorShaft", "MainMotorConn",
    "WSMotorBody", "WSMotorBoss", "WSMotorShaft", "WSMotorConn",
    "SideMotorRBody", "SideMotorRBoss", "SideMotorRShaft", "SideMotorRConn",
    "SideMotorLBody", "SideMotorLShaft", "GArmLidR", "GArmLidL", "BatteryCase",
    "ShellRightJ", "ShellLeftJ",
)
shapes = {}
lines = []
for name in want:
    obj = doc.getObject(name)
    if obj is None:
        lines.append(f"missing {name}")
        continue
    shapes[name] = world(obj)
    lines.append(boxline(name, shapes[name]))
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
