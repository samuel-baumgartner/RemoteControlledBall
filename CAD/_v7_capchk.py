"""Does the moved cap still hit the gear or the motor?"""
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v7.FCStd")
out = open("/home/cybersaemi/projects/RemoteControlledBall/CAD/_out_v7cap.txt", "w")


def bb(s):
    b = s.BoundBox
    return f"[{b.XMin:.1f}..{b.XMax:.1f}, {b.YMin:.1f}..{b.YMax:.1f}, {b.ZMin:.1f}..{b.ZMax:.1f}] {s.Volume:.0f}"


cap = d.getObject("CapL").Shape
for n in ("GArmGearL", "GArmPinionL", "SideMotorL", "GSideExtL", "ShellLeftJ", "PendulumFrame"):
    c = cap.common(d.getObject(n).Shape)
    out.write(f"CapL x {n}: {c.Volume:.1f} {bb(c) if c.Volume > 0.01 else ''}\n")
out.write("CapL solids:\n")
for s in cap.Solids:
    out.write(f"  {bb(s)}\n")
out.close()
print("ok")
