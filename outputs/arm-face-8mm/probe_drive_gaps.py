"""Which elbow-drive pieces touch the shell and the 6802."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/drive_gaps.txt"
LINES = []


def say(line):
    LINES.append(line)
    print(line, flush=True)


def shown(obj):
    placed = obj.getGlobalPlacement()
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    if placed.Base.Length < 1e-7 and placed.Rotation.Angle < 1e-7:
        return raw
    try:
        return raw.transformGeometry(placed.toMatrix())
    except Exception:
        located = obj.Shape.copy()
        located.Placement = placed
        return located


def gap(a, b):
    try:
        hit = a.common(b).Volume
    except Exception:
        hit = -1
    try:
        dist = a.distToShape(b)[0]
    except Exception:
        dist = -1
    return hit, dist


doc = App.openDocument(PATH)
elbow = shown(doc.getObject("GElbowR"))
shell = shown(doc.getObject("ShellRightJ"))
bearing = shown(doc.getObject("PoleBearingR"))
housing = shown(doc.getObject("HousingR"))
for index, solid in enumerate(elbow.Solids):
    if solid.Volume < 2:
        continue
    shell_hit, shell_gap = gap(solid, shell)
    bear_hit, bear_gap = gap(solid, bearing)
    house_hit, house_gap = gap(solid, housing)
    say(
        f"[{index}] vol {solid.Volume:.0f}  "
        f"shell hit {shell_hit:.1f} gap {shell_gap:.2f}  "
        f"bearing hit {bear_hit:.1f} gap {bear_gap:.2f}  "
        f"housing hit {house_hit:.1f} gap {house_gap:.2f}"
    )

open(OUT, "w").write("\n".join(LINES) + "\n")
