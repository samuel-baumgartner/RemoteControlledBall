import math
import FreeCAD as App
doc = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd")

def world(n):
    o = doc.getObject(n)
    s = o.Shape.copy()
    s.Placement = o.getGlobalPlacement() * o.Placement.inverse() * s.Placement
    b = s.BoundBox
    print(f"{n:16} X {b.XMin:7.1f}..{b.XMax:6.1f} Y {b.YMin:6.1f}..{b.YMax:5.1f} Z {b.ZMin:6.1f}..{b.ZMax:5.1f} vol {s.Volume:.0f} faces {len(s.Faces)}", flush=True)
    return s

for n in ["GArmR","GArmL","GElbowR","GElbowL","GCncShield1","GCncShield2","GArmGearR","ShellRightJ","PendulumFrame","CapR"]:
    world(n)
el = world("GElbowR")
print("elbow solids", len(el.Solids), flush=True)
for i, s in enumerate(el.Solids):
    b = s.BoundBox
    print(f"  solid {i} vol {s.Volume:.0f} X {b.XMin:.1f}..{b.XMax:.1f} Y {b.YMin:.1f}..{b.YMax:.1f} Z {b.ZMin:.1f}..{b.ZMax:.1f}", flush=True)
# motor corner
motor = el.Solids[0]
r = 0
b = motor.BoundBox
for x in (b.XMin, b.XMax):
    for y in (b.YMin, b.YMax):
        for z in (b.ZMin, b.ZMax):
            r = max(r, math.sqrt(x*x+y*y+z*z))
print(f"first solid corner r {r:.1f}", flush=True)
print("DONE", flush=True)
