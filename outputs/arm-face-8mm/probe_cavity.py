"""Air map on the right side, for a second motor beside the elbow drive."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
V = App.Vector


def placed(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    doc = App.openDocument(PATH)
    frame = placed(doc.getObject("PendulumFrame"))
    shell = placed(doc.getObject("ShellRightJ"))
    side = placed(doc.getObject("SideMotorR"))
    elbow = placed(doc.getObject("GElbowR"))
    cap = placed(doc.getObject("CapR"))
    for x in (40, 55):
        print(f"\nX {x}", flush=True)
        print("    " + "".join(f"{z:5.0f}" for z in range(-40, 55, 10)), flush=True)
        for y in range(50, -55, -10):
            cells = []
            for z in range(-40, 55, 10):
                p = V(x, y, z)
                if shell.isInside(p, 0.2, True):
                    cells.append("S")
                elif elbow.isInside(p, 0.2, True):
                    cells.append("E")
                elif side.isInside(p, 0.2, True):
                    cells.append("M")
                elif cap.isInside(p, 0.2, True):
                    cells.append("C")
                elif frame.isInside(p, 0.2, True):
                    cells.append("#")
                else:
                    cells.append(".")
            print(f"{y:4.0f} " + "".join(f"{c:>5}" for c in cells), flush=True)
    App.closeDocument(doc.Name)


main()
