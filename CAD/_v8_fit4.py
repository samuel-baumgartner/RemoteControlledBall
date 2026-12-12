"""Skirt outside the cap, hub disc just before the bearing."""
import math
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v7.FCStd")
out = open(ROOT + "_out_v9fit4.txt", "w")
V = App.Vector
names = ("PendulumFrame", "ShellRightJ", "RingGear", "MainMotor", "CapR", "PoleBearingR", "GSideExtR", "GArmGearR")
objs = {n: d.getObject(n).Shape for n in names}


def annulus(x0, x1, r0, r1):
    outer = Part.makeCylinder(r1, x1 - x0, V(x0, 0, 0), V(1, 0, 0))
    inner = Part.makeCylinder(r0, (x1 - x0) + 2, V(x0 - 1, 0, 0), V(1, 0, 0))
    return outer.cut(inner)


def report(label, s):
    hits = []
    for name, o in objs.items():
        try:
            c = s.common(o).Volume
        except Exception as e:
            hits.append(f"{name} ERR {e}")
            continue
        if c > 0.5:
            hits.append(f"{name} {c:.0f}")
    # shell clearance: min section of inner ball over the x span
    out.write(f"{label}: {', '.join(hits) if hits else 'clear'}  vol {s.Volume:.0f}\n")
    out.flush()


report("teeth 68.5-72.5 r41.2-46.5", annulus(68.5, 72.5, 41.2, 46.5))
report("skirt 72.5-79.2 r43.2-46.5", annulus(72.5, 79.2, 43.2, 46.5))
report("hub 79.4-82.6 r7-46.5", annulus(79.4, 82.6, 7, 46.5))
report("hub 79.4-82.6 r7-45", annulus(79.4, 82.6, 7, 45))
# how close is the shell inner surface
for x in (70, 74, 78, 80, 82, 84):
    out.write(f"shell inner r at x {x} = {math.sqrt(94.5**2 - x*x):.2f}\n")
out.close()
print("fit4 done")
