"""Outboard of the main motor: which hand-motor box is actually empty."""
import FreeCAD as App
import Part

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
V = App.Vector
NAMES = [
    "PendulumFrame", "ShellRightJ", "GElbowR", "SideMotorR", "MainMotor",
    "GArmGearR", "CapR", "GCncShield1", "GBoard_stepdown", "GIntegralCaseBody",
]


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def main():
    doc = App.openDocument(PATH)
    solids = [(n, world(doc.getObject(n))) for n in NAMES]
    boxes = [
        ("L x28-62 same as F", Part.makeBox(34, 42, 42, V(28, -48, 0))),
        ("M x27-61 same as F", Part.makeBox(34, 42, 42, V(27, -48, 0))),
        ("N x28-62 y-50..-8 z-1..41", Part.makeBox(34, 42, 42, V(28, -50, -1))),
    ]
    solids = [(n, s) for n, s in solids if n in ("ShellRightJ", "MainMotor", "GArmGearR", "GElbowR", "SideMotorR")]
    for title, shape in boxes:
        hits = []
        for name, solid in solids:
            common = solid.common(shape)
            if common.Volume > 20:
                hits.append(f"{name}:{common.Volume:.0f}")
        c = shape.CenterOfMass
        print(f"{title} com {c.y:.0f},{c.z:.0f} {'CLEAR' if not hits else ' '.join(hits)}", flush=True)
    App.closeDocument(doc.Name)


main()
