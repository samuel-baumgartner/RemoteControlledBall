"""Does the hand motor and a steel balance crescent actually fit?"""
import math
import FreeCAD as App
import Part

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
V = App.Vector
STEEL = 7.85e-6
NAMES = [
    "PendulumFrame", "ShellRightJ", "GElbowR", "SideMotorR", "MainMotor",
    "GIntegralCaseBody", "CapR", "GCncShield1", "GCncShield2", "GBoard_stepdown",
    "GArmGearR", "GSideExtR", "PoleBearingR",
]


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def sector(x0, x1, r0, r1, a0, a1):
    ring = Part.makeCylinder(r1, x1 - x0, V(x0, 0, 0), V(1, 0, 0)).cut(
        Part.makeCylinder(r0, x1 - x0 + 2, V(x0 - 1, 0, 0), V(1, 0, 0))
    )
    # Keep atan2(z, y) between a0 and a1 (degrees). Cut away the rest with a pie of boxes.
    keep = Part.makeBox(x1 - x0 + 4, 0.2, 0.2, V(x0 - 2, 0, 0))
    steps = 24
    parts = []
    for i in range(steps):
        ang = math.radians(a0 + (a1 - a0) * (i + 0.5) / steps)
        y = math.cos(ang) * (r0 + r1) * 0.5
        z = math.sin(ang) * (r0 + r1) * 0.5
        thick = (r1 - r0) + 1.2
        parts.append(Part.makeBox(
            x1 - x0 + 2, thick, (r1 + 2) * math.radians(abs(a1 - a0) / steps) + 1.4,
            V(x0 - 1, y - thick * 0.5, z),
        ))
    # Boxes above are axis-aligned and a poor wedge. Build the sector by revolving a rectangle instead.
    return ring


def wedge(shape, a0, a1):
    """Cut a shape down to the atan2(z, y) interval, both angles negative and a0 < a1."""
    # Two planes through the X axis. A point is inside the wedge when it is
    # clockwise of the start ray and counterclockwise of the end ray.
    def cutter(angle, sign):
        # sign +1 removes the side where cross(ray, point) has the wrong sense
        rad = math.radians(angle)
        # ray direction (y, z)
        ry, rz = math.cos(rad), math.sin(rad)
        # a slab on the rejected side of the ray, 80 mm thick, from the ray outward
        # rejected side is -sign * perpendicular (rz, -ry)
        py, pz = sign * rz, -sign * ry
        length = 160.0
        thick = 90.0
        # box local: X along world X, Y along the ray, Z along the outward normal
        box = Part.makeBox(140, length, thick, V(-10, 0, 0))
        box.Placement = App.Placement(
            V(0, 0, 0),
            App.Rotation(V(1, 0, 0), V(0, ry, rz), V(0, py, pz), "XYZ"),
        )
        return box

    # For a negative sector (a0=-100, a1=-25), remove everything clockwise of a0
    # and everything counterclockwise of a1.
    return shape.cut(cutter(a0, -1)).cut(cutter(a1, 1))


def crescent(x0, x1, r0, r1, a0, a1):
    ring = Part.makeCylinder(r1, x1 - x0, V(x0, 0, 0), V(1, 0, 0)).cut(
        Part.makeCylinder(max(r0, 0.4), x1 - x0 + 4, V(x0 - 2, 0, 0), V(1, 0, 0))
    )
    return wedge(ring, a0, a1)


def report(title, shape, solids):
    hits = []
    for name, solid in solids:
        if shape.BoundBox.intersect(solid.BoundBox) is False and False:
            continue
        common = solid.common(shape)
        if common.Volume > 15:
            hits.append(f"{name}:{common.Volume:.0f}")
    center = shape.CenterOfMass
    mass = shape.Volume * STEEL
    print(
        f"{title} vol {shape.Volume:.0f} mass {mass:.3f} com {center.y:.1f},{center.z:.1f}"
        f"  {'CLEAR' if not hits else ' '.join(hits)}",
        flush=True,
    )


def main():
    doc = App.openDocument(PATH)
    solids = [(name, world(doc.getObject(name))) for name in NAMES if doc.getObject(name)]
    motors = [
        ("motor x8-42 y-30 z26", Part.makeBox(34, 42, 42, V(8, -51, 5))),
        ("motor x6-40 y-28 z22", Part.makeBox(34, 42, 42, V(6, -49, 1))),
        ("motor x10-44 y-36 z20", Part.makeBox(34, 42, 42, V(10, -57, -1))),
        ("motor x4-38 y-24 z20", Part.makeBox(34, 42, 42, V(4, -45, -1))),
        ("motor x12-46 y-40 z30", Part.makeBox(34, 42, 42, V(12, -61, 9))),
    ]
    for title, shape in motors:
        report(title, shape, solids)
    weights = [
        ("crescent A", crescent(46, 76, 40, 58, -100, -28)),
        ("crescent B", crescent(48, 74, 44, 60, -95, -32)),
        ("plate x48-78 y18-44 z-46--20", Part.makeBox(30, 26, 26, V(48, 18, -46))),
        ("plate x50-80 y24-50 z-50--24", Part.makeBox(30, 26, 26, V(50, 24, -50))),
    ]
    for title, shape in weights:
        report(title, shape, solids)
    App.closeDocument(doc.Name)


main()
