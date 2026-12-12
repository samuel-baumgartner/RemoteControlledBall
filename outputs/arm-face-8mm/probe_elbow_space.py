"""Where the elbow, the belts, the shell and the outer bearing sit."""
import FreeCAD as App

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/elbow_space.txt"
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


def box(shape):
    b = shape.BoundBox
    return (
        f"vol {shape.Volume:.0f}  x {b.XMin:.1f}..{b.XMax:.1f}  "
        f"y {b.YMin:.1f}..{b.YMax:.1f}  z {b.ZMin:.1f}..{b.ZMax:.1f}"
    )


def gap(a, b):
    try:
        return a.distToShape(b)[0]
    except Exception as exc:
        return f"err {exc}"


doc = App.openDocument(PATH)
names = (
    "ShellRightJ", "BearingOuterR", "BearingInnerR", "GArmGearR",
    "GArmR", "GArmLinkR", "GElbowR", "GCableRibs", "SideMotorR", "CapR",
)
shapes = {}
for name in names:
    obj = doc.getObject(name)
    if obj is None:
        say(f"missing {name}")
        continue
    shape = shown(obj)
    shapes[name] = shape
    vis = "?"
    try:
        vis = obj.ViewObject.Visibility
    except Exception:
        pass
    say(f"{name} vis {vis} label {obj.Label}")
    say(f"  {box(shape)} solids {len(shape.Solids)}")

link = shapes.get("GArmLinkR")
shell = shapes.get("ShellRightJ")
bearing = shapes.get("BearingOuterR")
arm = shapes.get("GArmR")
if link is not None:
    say("link solids")
    for solid in link.Solids:
        if solid.Volume < 5:
            continue
        extra = ""
        if shell is not None:
            extra += f"  shell {gap(solid, shell)}"
        if bearing is not None:
            extra += f"  bearing {gap(solid, bearing)}"
        if arm is not None:
            extra += f"  arm {gap(solid, arm)}"
        say(f"  {box(solid)}{extra}")

if "GElbowR" in shapes and shell is not None:
    say(f"elbow-shell {gap(shapes['GElbowR'], shell)}")
    if bearing is not None:
        say(f"elbow-bearing {gap(shapes['GElbowR'], bearing)}")
    if arm is not None:
        say(f"elbow-arm {gap(shapes['GElbowR'], arm)}")
    if link is not None:
        say(f"elbow-link {gap(shapes['GElbowR'], link)}")

open(OUT, "w").write("\n".join(LINES) + "\n")
