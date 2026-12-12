"""Bore stack, gear hub, and room for a second motor on the axle."""
import math
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
V = App.Vector


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def rad_at(shape, x, angles=16):
    found = 0.0
    hole = 0.0
    for step in range(angles):
        ang = math.pi * 2 * step / angles
        r = 0.4
        solid = False
        while r < 20:
            hit = shape.isInside(V(x, math.cos(ang) * r, math.sin(ang) * r), 0.02, True)
            if hit and not solid:
                hole = max(hole, r - 0.35)
                solid = True
            if solid and not hit:
                found = max(found, r - 0.35)
                break
            if hit:
                found = max(found, r)
            r += 0.35
    return hole, found


def main():
    doc = App.openDocument(PATH)
    names = (
        "GSideExtR", "GArmGearR", "PendulumFrame", "GArmR", "ShellRightJ",
        "PoleBearingR", "GElbowR",
    )
    shapes = {name: world(doc.getObject(name)) for name in names}
    for name in ("GSideExtR", "GArmGearR", "PendulumFrame"):
        shape = shapes[name]
        print(f"\n{name} vol {shape.Volume:.1f} x {shape.BoundBox.XMin:.1f}..{shape.BoundBox.XMax:.1f}", flush=True)
        for x in (62, 70, 80, 88, 92, 96, 99, 102, 104):
            hole, outer = rad_at(shape, x)
            if outer < 0.5 and hole < 0.5:
                continue
            print(f"  x {x:5.0f}  hole {hole:.2f}  outer {outer:.2f}", flush=True)
    arm = shapes["GArmR"]
    print("\narm bore", flush=True)
    for x in (100, 102, 104, 106):
        hole, outer = rad_at(arm, x)
        print(f"  x {x:5.0f}  hole {hole:.2f}  outer {outer:.2f}", flush=True)
    # Elbow solids
    print("\nelbow solids", flush=True)
    for solid in shapes["GElbowR"].Solids:
        box = solid.BoundBox
        c = solid.CenterOfMass
        print(
            f"  vol {solid.Volume:8.1f}  x {box.XMin:6.1f}..{box.XMax:6.1f}"
            f"  y {c.y:6.1f} z {c.z:6.1f}",
            flush=True,
        )
    App.closeDocument(doc.Name)


main()
