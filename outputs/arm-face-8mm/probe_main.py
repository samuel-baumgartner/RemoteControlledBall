"""Where the main motor actually is, so the hand motor can sit beside it."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
V = App.Vector


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    doc = App.openDocument(PATH)
    shape = world(doc.getObject("MainMotor"))
    box = shape.BoundBox
    solids = list(shape.Solids)
    vol = sum(s.Volume for s in solids)
    com = sum((s.CenterOfMass * s.Volume for s in solids), V()) * (1.0 / vol)
    print(
        f"vol {vol:.0f} solids {len(solids)} "
        f"x {box.XMin:.0f}..{box.XMax:.0f} y {box.YMin:.0f}..{box.YMax:.0f} "
        f"z {box.ZMin:.0f}..{box.ZMax:.0f} com {com.x:.1f},{com.y:.1f},{com.z:.1f}",
        flush=True,
    )
    for index, solid in enumerate(solids):
        b = solid.BoundBox
        print(
            f"  solid {index} vol {solid.Volume:.0f} "
            f"x {b.XMin:.0f}..{b.XMax:.0f} y {b.YMin:.0f}..{b.YMax:.0f} "
            f"z {b.ZMin:.0f}..{b.ZMax:.0f}",
            flush=True,
        )
    ys = list(range(20, -81, -10))
    zs = list(range(-20, 81, 10))
    for x in (0, 15, 30, 45, 60):
        print(f"\nX {x}", flush=True)
        print("     " + "".join(f"{z:5d}" for z in zs), flush=True)
        for y in ys:
            row = f"{y:4d} "
            for z in zs:
                row += "    #" if shape.isInside(V(x, y, z), 0.3, True) else "    ."
            print(row, flush=True)
    App.closeDocument(doc.Name)


main()
