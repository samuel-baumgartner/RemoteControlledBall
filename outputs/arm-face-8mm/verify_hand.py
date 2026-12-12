"""Reopen the saved ball and confirm the hand joint survived the colour restore."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
V = App.Vector


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def solids(shape):
    return [s for s in shape.Solids if s.Volume > 1]


def main():
    doc = App.openDocument(PATH)
    needed = [
        "GArmR", "GArmL", "GArmLinkR", "GArmLinkL", "GElbowR", "GElbowL",
        "GHandMassR", "GHandMassL", "GSideExtR", "GSideExtL", "GArmGearR",
        "PendulumFrame", "ShellRightJ", "ShellLeftJ", "GCncShield1", "GCncShield2",
    ]
    missing = [name for name in needed if doc.getObject(name) is None]
    print("missing", missing or "none", flush=True)
    for left, right in (
        ("GArmR", "GArmL"), ("GArmLinkR", "GArmLinkL"), ("GElbowR", "GElbowL"),
        ("GHandMassR", "GHandMassL"), ("GSideExtR", "GSideExtL"), ("GArmGearR", "GArmGearL"),
    ):
        a = world(doc.getObject(left)).Volume
        b = world(doc.getObject(right)).Volume
        print(f"{left} {a:.1f}  {right} {b:.1f}  delta {abs(a - b):.2f}", flush=True)
    frame = world(doc.getObject("PendulumFrame"))
    ext = world(doc.getObject("GSideExtR"))
    elbow = world(doc.getObject("GElbowR"))
    print(f"frame solids {len(solids(frame))} vol {frame.Volume:.1f}", flush=True)
    print(f"extension solids {len(solids(ext))} elbow solids {len(solids(elbow))} faces {len(elbow.Faces)}", flush=True)
    print(f"shells {doc.getObject('ShellRightJ').Shape.Volume:.1f} {doc.getObject('ShellLeftJ').Shape.Volume:.1f}", flush=True)
    for name in ("GCncShield1", "GCncShield2"):
        shape = doc.getObject(name).Shape
        box = shape.BoundBox
        print(f"{name} {shape.Volume:.1f} {box.XLength:.1f}x{box.YLength:.1f}x{box.ZLength:.1f}", flush=True)
    print("stub solid", ext.isInside(V(101, 0, 6), 0.05, True), "bore air", not ext.isInside(V(101, 0, 0), 0.05, True), flush=True)
    print("journal", ext.isInside(V(91.5, 0, 6), 0.05, True), flush=True)
    for point, want in ((V(32, 12, 46.5), True), (V(32, 18, 46.5), False), (V(-2, 36, 35.4), True)):
        print(f"coil {tuple(point)} {frame.isInside(point, 0.05, True) == want}", flush=True)
    # The limb is its own object, so removing it leaves the drives.
    names = {s.Volume // 1000 for s in solids(elbow)}
    print("elbow solid volumes", [round(s.Volume, 1) for s in solids(elbow)], flush=True)
    App.closeDocument(doc.Name)


main()
