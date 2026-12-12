"""What part of the frame stops the motor on its way out."""
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v7.FCStd")
motor = d.getObject("SideMotorL").Shape
frame = d.getObject("PendulumFrame").Shape
for t in (8, 20, 40):
    m = motor.copy()
    m.translate(App.Vector(-t, 0, 0))
    c = m.common(frame)
    b = c.BoundBox
    print(f"t {t} vol {c.Volume:.0f}  x {b.XMin:.1f}..{b.XMax:.1f}  y {b.YMin:.1f}..{b.YMax:.1f}  z {b.ZMin:.1f}..{b.ZMax:.1f}")
