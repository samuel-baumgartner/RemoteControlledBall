"""Radial slices of the upper arm and what shares the stub."""
import math
import FreeCAD as App
import Part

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
    print(f"ext vs link {ext.common(link).Volume:.1f}", flush=True)
    print(f"ext vs arm {ext.common(arm).Volume:.1f}", flush=True)
    for x in (100, 102, 103, 104, 105, 106):
        marks = []
        for deg in range(0, 360, 30):
            a = math.radians(deg)
            last = 0
            for r10 in range(30, 160, 5):
                r = r10 / 10.0
                if arm.isInside(V(x, r * math.cos(a), r * math.sin(a)), 0.04, True):
                    last = r
            marks.append(f"{deg}:{last:.1f}")
        print(f"x{x} " + " ".join(marks), flush=True)
    # Candidate collar seat: does the shell reach it?
    seat = Part.makeCylinder(10.0, 1.6, V(103.4, 0, 0), V(1, 0, 0))
    seat = seat.cut(Part.makeCylinder(5.4, 2.0, V(103.2, 0, 0), V(1, 0, 0)))
    print(f"seat vs shell {seat.common(shell).Volume:.1f}", flush=True)
    print(f"seat vs link {seat.common(link).Volume:.1f}", flush=True)
    print(f"seat vs ext {seat.common(ext).Volume:.1f}", flush=True)
    print(f"seat vs arm {seat.common(arm).Volume:.1f}", flush=True)
    App.closeDocument(doc.Name)


main()
