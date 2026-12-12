"""Which boxes are actually empty, for the hand motor and a balancing weight."""
import FreeCAD as App
import Part

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
V = App.Vector
NAMES = [
    "PendulumFrame", "ShellRightJ", "ShellLeftJ", "GElbowR", "GElbowL",
    "SideMotorR", "SideMotorL", "MainMotor", "GIntegralCaseBody", "BatteryCase",
    "CapR", "CapL", "GCncShield1", "GCncShield2", "GBoard_stepdown",
    "GArmGearR", "GArmGearL", "GSideExtR", "PoleBearingR",
]


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def box(x0, x1, y, z, dy, dz):
    return Part.makeBox(x1 - x0, dy, dz, V(x0, y - dy / 2, z - dz / 2))


def main():
    doc = App.openDocument(PATH)
    solids = []
    for name in NAMES:
        obj = doc.getObject(name)
        if obj is None:
            print("missing", name, flush=True)
            continue
        solids.append((name, world(obj)))
    # motor 34 x 42 x 42, and a few steel plates
    trials = [
        ("motor A x-18..16 y12 z8", box(-18, 16, 12, 8, 42, 42)),
        ("motor B x-8..26 y12 z8", box(-8, 26, 12, 8, 42, 42)),
        ("motor C x20..54 y-34 z30", box(20, 54, -34, 30, 42, 42)),
        ("motor D x18..52 y-40 z36", box(18, 52, -40, 36, 42, 42)),
        ("motor E x22..56 y-28 z34", box(22, 56, -28, 34, 42, 42)),
        ("weight (-12,-8) 30 cube", box(0, 30, -12, -8, 30, 30)),
        ("weight (28,-22) 26 cube", box(8, 34, 28, -22, 26, 26)),
        ("weight (40,40) 24 cube", box(20, 44, 40, 40, 24, 24)),
        ("weight (-40,-36) 24 cube", box(16, 40, -40, -36, 24, 24)),
        ("plate y-55 z20 50x16x36", box(8, 58, -55, 20, 16, 36)),
    ]
    for title, shape in trials:
        hits = []
        for name, solid in solids:
            common = solid.common(shape)
            if common.Volume > 20:
                hits.append(f"{name}:{common.Volume:.0f}")
        print(title, "CLEAR" if not hits else " ".join(hits), flush=True)
    App.closeDocument(doc.Name)


main()
