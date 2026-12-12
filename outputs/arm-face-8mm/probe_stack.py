"""Second v2 CNC shield stacked on the first. Clearance at rest and when the pendulum leans."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/stack.txt"
GAP = 2.0


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    lines = []
    doc = App.openDocument(PATH)
    shield = world(doc.getObject("GCncShield1"))
    second = shield.copy()
    second.translate(V(0, 0, shield.BoundBox.ZLength + GAP))
    parent = None
    for obj in doc.getObject("GCncShield1").InList:
        lines.append(f"parent {obj.Name} {obj.TypeId}")
    shapes = []
    for obj in doc.Objects:
        if obj.Name == "GCncShield1" or not hasattr(obj, "Shape") or obj.Shape.isNull():
            continue
        if obj.Shape.Volume < 20:
            continue
        try:
            shapes.append((obj.Name, world(obj)))
        except Exception:
            pass
    hits = []
    for name, solid in shapes:
        bb = solid.BoundBox
        sb = second.BoundBox
        if bb.XMax < sb.XMin or bb.XMin > sb.XMax or bb.YMax < sb.YMin or bb.YMin > sb.YMax or bb.ZMax < sb.ZMin or bb.ZMin > sb.ZMax:
            continue
        vol = second.common(solid).Volume
        if vol > 0.5:
            hits.append((vol, name))
    hits.sort(reverse=True)
    lines.append(f"rest hits {len(hits)}")
    lines.extend(f"  {name} {vol:.1f}" for vol, name in hits[:12])
    bb = second.BoundBox
    lines.append(
        f"second {bb.XLength:.2f}x{bb.YLength:.2f}x{bb.ZLength:.2f} "
        f"z {bb.ZMin:.2f}..{bb.ZMax:.2f} vol {second.Volume:.1f}"
    )
    shell = None
    for name in ("ShellRightJ", "ShellLeftJ"):
        solid = world(doc.getObject(name))
        shell = solid if shell is None else shell.fuse(solid)
    for angle in (-60, -40, -20, 20, 40, 60):
        spun = second.copy()
        spun.rotate(V(0, 0, 0), V(1, 0, 0), angle)
        vol = spun.common(shell).Volume
        lines.append(f"lean {angle:+d} shell {vol:.1f}")
    text = "\n".join(lines) + "\n"
    open(OUT, "w").write(text)
    print(text, flush=True)


main()
