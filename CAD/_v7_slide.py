"""Is the side-motor pocket actually open enough to slide a NEMA17 in?"""
import json
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v7.FCStd")
motor = d.getObject("SideMotorL").Shape
frame = d.getObject("PendulumFrame").Shape
gear = d.getObject("GArmGearL").Shape
cap = d.getObject("CapL").Shape
# slide the seated motor further outboard (-x). Report intersection volume.
rows = []
for t in (0, 5, 10, 15, 20, 30, 40, 55, 70):
    m = motor.copy()
    m.translate(App.Vector(-t, 0, 0))
    def vol(a, b):
        try:
            return a.common(b).Volume
        except Exception:
            return -1
    rows.append((t, vol(m, frame), vol(m, gear), vol(m, cap)))
# also: frame opening, section area isn't easy. bbox of motor vs a box through the mouth.
print("t_outboard frame gear cap")
for r in rows:
    print("%.0f  frame %.0f  gear %.0f  cap %.0f" % r)
json.dump(rows, open("/home/cybersaemi/projects/RemoteControlledBall/CAD/_v7_slide.json", "w"))
