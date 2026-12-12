"""Section the left side so the cap, gear and motor pocket can be seen together."""
import json
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App

d = App.openDocument("/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v7.FCStd")
V = App.Vector
out = {}


def wires(shape, normal, dist):
    sec = shape.slice(normal, dist)
    lines = []
    for w in sec:
        for e in w.Edges:
            pts = e.discretize(24)
            lines.append([[round(p.x, 2), round(p.y, 2), round(p.z, 2)] for p in pts])
    return lines


names = ["PendulumFrame", "CapL", "CapR", "GArmGearL", "GArmPinionL", "SideMotorL", "ShellLeftJ", "GSideExtL"]
shapes = {n: d.getObject(n).Shape for n in names}
for n, s in shapes.items():
    b = s.BoundBox
    out[n] = [round(b.XMin, 1), round(b.XMax, 1), round(b.YMin, 1), round(b.YMax, 1), round(b.ZMin, 1), round(b.ZMax, 1)]

# axle plane, motor-axis plane, and a plane just inboard of the left cap
cuts = {
    "y0": (V(0, 1, 0), 0.0),
    "y3": (V(0, 1, 0), 3.0),
    "x-70": (V(1, 0, 0), -70.0),
    "x-50": (V(1, 0, 0), -50.0),
}
secs = {}
for key, (n, dist) in cuts.items():
    secs[key] = {name: wires(shapes[name], n, dist) for name in
                 ("PendulumFrame", "CapL", "GArmGearL", "SideMotorL")}
out["sections"] = secs
json.dump(out, open("/home/cybersaemi/projects/RemoteControlledBall/CAD/_v7_slice.json", "w"))
print("wrote", {k: {n: len(v) for n, v in secs[k].items()} for k in secs})
