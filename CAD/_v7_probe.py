"""Bboxes of the collisions still open in v7."""
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v7.FCStd")
out = open("/home/cybersaemi/projects/RemoteControlledBall/CAD/_out_v7probe.txt", "w")


def bb(s):
    b = s.BoundBox
    return f"[{b.XMin:.1f}..{b.XMax:.1f}, {b.YMin:.1f}..{b.YMax:.1f}, {b.ZMin:.1f}..{b.ZMax:.1f}] vol {s.Volume:.1f}"


pairs = [
    ("PendulumFrame", "CapR"),
    ("MainGear", "GArmGearR"),
    ("SideMotorL", "CapL"),
    ("SideMotorL", "GArmPinionL"),
    ("SideMotorR", "GArmPinionR"),
    ("GArmGearR", "CapR"),
    ("GArmPinionR", "CapR"),
]
for a, b in pairs:
    c = d.getObject(a).Shape.common(d.getObject(b).Shape)
    out.write(f"{a} x {b} {bb(c)}\n")
for n in ("SideMotorLShaft", "SideMotorRShaft", "GArmSaddle", "MainGear", "GArmGearR"):
    s = d.getObject(n).Shape
    out.write(f"{n} {bb(s)}\n")
out.close()
