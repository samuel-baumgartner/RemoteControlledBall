"""Dump V7 arm-drive and main-drive stations so V8 can put the side steppers inside an internal gear."""
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v7.FCStd")
P = d.getObject("Params")
out = open(ROOT + "_out_v9probe.txt", "w")
keys = [k for k in P.PropertiesList if not k.startswith("Expression")]
for k in sorted(keys):
    try:
        v = getattr(P, k)
        out.write(f"{k} = {v}\n")
    except Exception as e:
        out.write(f"{k} ERR {e}\n")

def bb(name):
    o = d.getObject(name)
    if o is None or not hasattr(o, "Shape"):
        out.write(f"{name}: missing\n")
        return
    b = o.Shape.BoundBox
    out.write(f"{name}: x {b.XMin:.2f}..{b.XMax:.2f}  y {b.YMin:.2f}..{b.YMax:.2f}  z {b.ZMin:.2f}..{b.ZMax:.2f}  vol {o.Shape.Volume:.0f}\n")

out.write("\n--- boxes ---\n")
for n in ("SideMotorR", "SideMotorL", "GArmGearR", "GArmPinionR", "GArmLidR", "MainMotor", "MainGear",
          "RingGear", "ShellRightJ", "PendulumFrame", "CapR", "GSideExtR", "PoleBearingR", "GArmR"):
    bb(n)
out.close()
print("wrote probe")
