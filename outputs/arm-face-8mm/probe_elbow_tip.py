"""Where the upper arm ends, and where the belts sit."""
import FreeCAD as App

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/elbow_tip.txt"
UY, UZ = 22.0, -45.0
LENGTH = (UY * UY + UZ * UZ) ** 0.5
UY, UZ = UY / LENGTH, UZ / LENGTH
CX = 106.4


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    lines = []
    doc = App.openDocument(PATH)
    arm = world(doc.getObject("GArmR"))
    link = world(doc.getObject("GArmLinkR"))
    best = -1e9
    best_p = None
    # Vertices are enough to find the tip along the arm.
    for vertex in arm.Vertexes:
        p = vertex.Point
        along = (p.y - 0) * UY + (p.z - 0) * UZ
        if along > best:
            best = along
            best_p = p
    lines.append(f"arm tip along {best:.1f} at {best_p.x:.1f},{best_p.y:.1f},{best_p.z:.1f}")
    lines.append(f"elbow point would be {CX + 0:.1f},{UY * LENGTH:.1f},{UZ * LENGTH:.1f}")
    for solid in link.Solids:
        if solid.Volume < 5:
            continue
        b = solid.BoundBox
        lines.append(
            f"link {solid.Volume:.0f} {b.XLength:.1f}x{b.YLength:.1f}x{b.ZLength:.1f} "
            f"x {b.XMin:.1f}..{b.XMax:.1f} y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}"
        )
    text = "\n".join(lines) + "\n"
    open(OUT, "w").write(text)
    print(text, flush=True)


main()
