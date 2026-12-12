"""Break the old elbow drive into solids and find the real shoulder bearing."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/elbow_parts.txt"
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


doc = App.openDocument(PATH)
for name in (
    "GElbowR", "PoleBearingR", "HousingR", "GArmSweep", "GOutputSpacerR",
    "GPoleAdapterR", "CapR",
):
    obj = doc.getObject(name)
    if obj is None:
        say(f"missing {name}")
        continue
    shape = shown(obj)
    say(f"{name} {obj.Label}")
    say(f"  {box(shape)} solids {len(shape.Solids)}")
    if name == "GElbowR":
        for index, solid in enumerate(shape.Solids):
            if solid.Volume < 2:
                continue
            say(f"  [{index}] {box(solid)}")

open(OUT, "w").write("\n".join(LINES) + "\n")
