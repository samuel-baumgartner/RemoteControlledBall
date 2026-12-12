import FreeCAD as App
import Part
V = App.Vector
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    return s

# 34 mm body along X, 42 face, center (40, 24, 0) so y,z moment stays near the axle height
box = Part.makeBox(34, 42, 42, V(23, 3, -21))
names = ["PendulumFrame","SideMotorR","MainMotor","GArmGearR","Battery","WSMotor","GCoins",
         "GCncShield1","GBoard_stepdown","ShellRightJ"]
for n in names:
    sh = world(n)
    vol = box.common(sh).Volume
    print(f"{n:16} {vol:8.1f} mm3", flush=True)
c = box.BoundBox
print(f"box X {c.XMin:.0f}..{c.XMax:.0f} Y {c.YMin:.0f}..{c.YMax:.0f} Z {c.ZMin:.0f}..{c.ZMax:.0f}", flush=True)
print("DONE", flush=True)
