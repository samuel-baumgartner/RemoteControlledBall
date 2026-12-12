"""Clearance if the right side stepper moves in to the 15/75 internal centre distance.

The frame pocket is expression-driven and would move with the motor, so the frame hit is only a hint.
Hits on the main motor, battery, weight-shift motor and a solid axle cylinder are real.
"""
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v7.FCStd")
out = open(ROOT + "_out_v9fit.txt", "w")
motor = d.getObject("SideMotorR").Shape
names = ["MainMotor", "Battery", "WSMotor", "GCoins", "ShellRightJ", "GArmGearR", "CapR", "PoleBearingR", "GSideExtR"]
shapes = {n: d.getObject(n).Shape for n in names}
# axle keep-out: 15 mm OD tube over the motor's x, and a 20 mm OD one
axle = Part.makeCylinder(7.5, 160, App.Vector(-80, 0, 0), App.Vector(1, 0, 0))
axle20 = Part.makeCylinder(10.0, 160, App.Vector(-80, 0, 0), App.Vector(1, 0, 0))
shapes["axle15"] = axle
shapes["axle20"] = axle20

cy, cz, cd = -27.4, -23.350374729327154, 36.0
uy, uz = cy / cd, cz / cd


def moved(inward, dx=0.0):
    m = motor.copy()
    m.translate(App.Vector(dx, -uy * inward, -uz * inward))
    return m


def vol(a, b):
    try:
        return a.common(b).Volume
    except Exception as e:
        return -1


out.write("inward cd " + " ".join(f"{n:>12}" for n in shapes) + "\n")
for inward in (0, 6, 12, 16):
    m = moved(inward)
    vals = [vol(m, s) for s in shapes.values()]
    out.write(f"{inward:6.1f} {cd-inward:5.1f} " + " ".join(f"{v:12.1f}" for v in vals) + "\n")
    out.flush()

out.write("\n# cd 24 (inward 12), slide the motor outboard (+x) toward the gear\n")
for dx in (8, 20, 36, 48):
    m = moved(12, dx)
    b = m.BoundBox
    out.write(f"dx {dx:.0f} motor x {b.XMin:.1f}..{b.XMax:.1f} y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}\n")
    vals = [vol(m, shapes[n]) for n in ("MainMotor", "Battery", "WSMotor", "ShellRightJ", "CapR", "axle15", "PoleBearingR")]
    out.write("   " + " ".join(f"{n} {v:.0f}" for n, v in zip(
        ("main", "batt", "ws", "shell", "cap", "axle", "brg"), vals)) + "\n")
    out.flush()
out.close()
print("fit done")
