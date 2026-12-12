"""Zoomed sections of the left pole: shell, cap, frame, gear, motor."""
import json
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v7.FCStd")
V = App.Vector


def wires(shape, normal, dist):
    lines = []
    for w in shape.slice(normal, dist):
        for e in w.Edges:
            pts = e.discretize(20)
            lines.append([[round(p.x, 2), round(p.y, 2), round(p.z, 2)] for p in pts])
    return lines


names = ["PendulumFrame", "CapL", "GArmGearL", "SideMotorL", "ShellLeftJ"]
shapes = {n: d.getObject(n).Shape for n in names}
cuts = {"y0": (V(0, 1, 0), 0.0), "y3": (V(0, 1, 0), 3.0), "z-36": (V(0, 0, 1), -36.0)}
secs = {k: {n: wires(shapes[n], *c) for n in names} for k, c in cuts.items()}
json.dump(secs, open("/home/cybersaemi/projects/RemoteControlledBall/CAD/_v7_slice2.json", "w"))
print("ok")
