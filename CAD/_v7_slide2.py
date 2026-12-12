"""Which direction can the seated left motor leave without hitting the frame?"""
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v7.FCStd")
motor = d.getObject("SideMotorL").Shape
frame = d.getObject("PendulumFrame").Shape
gear = d.getObject("GArmGearL").Shape
dirs = {
    "down": App.Vector(0, 0, -1),
    "up": App.Vector(0, 0, 1),
    "fwd": App.Vector(0, 1, 0),
    "back": App.Vector(0, -1, 0),
}
for name, v in dirs.items():
    print(name)
    for t in (5, 15, 30, 45, 60):
        m = motor.copy()
        m.translate(v * t)
        fv = m.common(frame).Volume
        gv = m.common(gear).Volume
        print(f"  {t:5.0f}  frame {fv:.0f}  gear {gv:.0f}")
