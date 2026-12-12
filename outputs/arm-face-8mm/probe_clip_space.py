"""Map the open plastic around the shoulder stub and the hand pin."""
import FreeCAD as App

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    doc = App.openDocument(PATH)
    arm = world(doc.getObject("GArmR"))
    link = world(doc.getObject("GArmLinkR"))
    ext = world(doc.getObject("GSideExtR"))
    shell = world(doc.getObject("ShellRightJ"))
    print("ARM near the stub", flush=True)
    for x in (99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 110, 112):
        row = []
        for r, y, z in ((0, 0, 0), (6, 0, 0), (8, 0, 0), (10, 0, 0), (8, -8, 0), (0, -10, 0), (0, 0, 8), (0, 8, 0), (0, 0, -8)):
            row.append("1" if arm.isInside(V(x, y, z), 0.05, True) else "0")
        print(f"  x{x:5.0f}  " + " ".join(row), flush=True)
    print("EXT near the stub", flush=True)
    for x in (96, 98, 100, 102, 103, 104, 105, 106, 108):
        row = []
        for r in (0, 3, 5, 6.5, 7.2, 7.6, 8.5):
            row.append("1" if ext.isInside(V(x, -r, 0), 0.05, True) else "0")
        print(f"  x{x:5.0f}  " + " ".join(row), flush=True)
    print("LINK near the axis", flush=True)
    for solid in link.Solids:
        b = solid.BoundBox
        if b.XMin < 112 and b.ZMin > -20:
            print(
                f"  vol {solid.Volume:7.0f} x {b.XMin:.1f}..{b.XMax:.1f}"
                f" y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}",
                flush=True,
            )
    print("FORE and PIN", flush=True)
    for solid in link.Solids:
        b = solid.BoundBox
        if b.ZMin < -60 or (b.YLength > 16 and b.XLength < 8):
            print(
                f"  vol {solid.Volume:7.0f} x {b.XMin:.1f}..{b.XMax:.1f}"
                f" y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}",
                flush=True,
            )
    # Shell clearance under the hinge.
    print("shell at hinge samples", flush=True)
    for y, z in ((22, -66), (22, -80), (11, -66), (33, -66), (22, -100)):
        p = V(109.2, y, z)
        print(f"  {y},{z} shell {shell.isInside(p, 0.05, True)} r {p.Length:.1f}", flush=True)
    App.closeDocument(doc.Name)


main()
