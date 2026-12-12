"""Occupancy at four X planes, so the hand motor and its balance weight have a real home."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
V = App.Vector
CHECKS = [
    ("S", "ShellRightJ"),
    ("F", "PendulumFrame"),
    ("E", "GElbowR"),
    ("M", "SideMotorR"),
    ("N", "MainMotor"),
    ("B", "GIntegralCaseBody"),
    ("C", "CapR"),
    ("H", "GCncShield1"),
    ("D", "GBoard_stepdown"),
    ("G", "GArmGearR"),
    ("X", "GSideExtR"),
]


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    doc = App.openDocument(PATH)
    shapes = []
    for mark, name in CHECKS:
        obj = doc.getObject(name)
        shapes.append((mark, world(obj) if obj else None))
    ys = list(range(70, -71, -10))
    zs = list(range(-60, 61, 10))
    for x in (35, 50, 65, 80):
        print(f"\nX {x}", flush=True)
        print("     " + "".join(f"{z:5d}" for z in zs), flush=True)
        for y in ys:
            row = f"{y:4d} "
            for z in zs:
                mark = "."
                point = V(x, y, z)
                for code, shape in shapes:
                    if shape is not None and shape.isInside(point, 0.2, True):
                        mark = code
                        break
                row += f"{mark:>5s}"
            print(row, flush=True)
    App.closeDocument(doc.Name)


main()
