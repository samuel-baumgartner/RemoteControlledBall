import FreeCAD as App
import Part
V=App.Vector
doc=App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")
def world(n):
    o=doc.getObject(n); s=o.Shape.copy()
    s.Placement=o.getGlobalPlacement()*o.Placement.inverse()*s.Placement
    return s
# center y=36 so the body starts at y=15, past the frame band seen at x=40
box=Part.makeBox(34, 42, 42, V(18, 15, -21))
for n in ["PendulumFrame","SideMotorR","MainMotor","GArmGearR","WSMotor","ShellRightJ","GCoins","Battery"]:
    print(f"{n:16} {box.common(world(n)).Volume:8.1f}", flush=True)
print("DONE", flush=True)
