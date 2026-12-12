"""Does a sleeve around the right side motor fit, and where along x is there room for an internal ring?"""
import math
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v7.FCStd")
out = open(ROOT + "_out_v9fit2.txt", "w")
V = App.Vector
frame = d.getObject("PendulumFrame").Shape
shell = d.getObject("ShellRightJ").Shape
ring = d.getObject("RingGear").Shape
main = d.getObject("MainMotor").Shape
cap = d.getObject("CapR").Shape
batt = d.getObject("Battery").Shape
ws = d.getObject("WSMotor").Shape


def annulus(x0, x1, r0, r1):
    outer = Part.makeCylinder(r1, x1 - x0, V(x0, 0, 0), V(1, 0, 0))
    inner = Part.makeCylinder(r0, x1 - x0 + 2, V(x0 - 1, 0, 0), V(1, 0, 0))
    return outer.cut(inner)


def report(label, s):
    bits = []
    for name, o in (("frame", frame), ("shell", shell), ("ring", ring), ("main", main),
                    ("cap", cap), ("batt", batt), ("ws", ws)):
        c = s.common(o).Volume
        if c > 1:
            bits.append(f"{name} {c:.0f}")
    bb = s.BoundBox
    # shell section radius at the sleeve's outer x
    out.write(f"{label}  hits: {', '.join(bits) if bits else 'none'}\n")


# Ring in the air outside the holder, teeth beside the present gear, web outboard of the holder.
# Pitch radius 42 (105T x 0.8, CD stays 36 with a 15T pinion), rim to r=47, bore r=40.
report("ring teeth x68.5-72.5 r40-47", annulus(68.5, 72.5, 40, 47))
report("web disc x74.6-78.2 r6-47", annulus(74.6, 78.2, 6, 47))
report("ring further in x60-64 r40-47", annulus(60, 64, 40, 47))
report("ring at x50-54 r40-47", annulus(50, 54, 40, 47))

# Big sleeve around the motor body so the stepper sits inside the gear.
report("sleeve over motor x22-58 r59-66", annulus(22, 58, 59, 66))
report("tooth band x60-64 r40-48", annulus(60, 64, 40, 48))
out.close()
print("fit2 done")
