"""Does the upper arm clear the shell if it is twisted about the axle?"""
import FreeCAD as App

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def spun(shape, deg, dx):
    s = shape.copy()
    s.rotate(V(0, 0, 0), V(1, 0, 0), deg)
    s.translate(V(dx, 0, 0))
    return s


def main():
    doc = App.openDocument(PATH)
    arm = world(doc.getObject("GArmR"))
    shell = world(doc.getObject("ShellRightJ"))
    link = world(doc.getObject("GArmLinkR"))
    for deg in (-30, -36, -42, 30, 36):
        for dx in (0, 8, 20):
            moved = spun(arm, deg, dx)
            hit = moved.common(shell).Volume
            print(f"arm {deg:+4.0f} deg  dx {dx:4.0f}  shell {hit:.1f}", flush=True)
        # The limb comes off with the arm. The link stays, so only the arm is twisted on.
    # Hand swing about its own pin, inward.
    fore = None
    for solid in link.Solids:
        if solid.BoundBox.ZMin < -100:
            fore = solid
    print("fore", None if fore is None else round(fore.Volume), flush=True)
    for deg in (0, 20, 35, 50, 65, 80):
        s = fore.copy()
        s.rotate(V(109.2, 0, -66), V(0, 1, 0), deg)
        hit = s.common(shell).Volume
        print(f"hand {deg:4.0f}  shell {hit:.1f}  xmin {s.BoundBox.XMin:.1f}", flush=True)
    App.closeDocument(doc.Name)


main()
