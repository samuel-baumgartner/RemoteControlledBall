"""Hub disc just inboard of the cap."""
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v7.FCStd")
out = open(ROOT + "_out_v9fit5.txt", "w")
V = App.Vector
names = ("PendulumFrame", "ShellRightJ", "CapR", "GSideExtR", "PoleBearingR", "MainMotor")
objs = {n: d.getObject(n).Shape for n in names}


def annulus(x0, x1, r0, r1):
    outer = Part.makeCylinder(r1, x1 - x0, V(x0, 0, 0), V(1, 0, 0))
    inner = Part.makeCylinder(r0, (x1 - x0) + 2, V(x0 - 1, 0, 0), V(1, 0, 0))
    return outer.cut(inner)


def report(label, s):
    hits = []
    for name, o in objs.items():
        c = s.common(o).Volume
        if c > 0.5:
            hits.append(f"{name} {c:.0f}")
    out.write(f"{label}: {', '.join(hits) if hits else 'clear'}\n")
    out.flush()


report("hub 72.6-74.4 r6-46.5", annulus(72.6, 74.4, 6, 46.5))
report("hub 72.6-74.4 r30-46.5", annulus(72.6, 74.4, 30, 46.5))
report("hub 73.2-74.4 r6-46.5", annulus(73.2, 74.4, 6, 46.5))
# pinion body at the motor axis, the part outside the old r=31.6 bore
cy, cz = -27.4, -23.350374729327154
pin = Part.makeCylinder(8.0, 4.0, V(68.5, cy, cz), V(1, 0, 0))
report("pinion cyl r8 at axis x68.5-72.5", pin)
out.close()
print("fit5 done")
