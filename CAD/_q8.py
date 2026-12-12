import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/projects/RemoteControlledBall/CAD/generator")
import FreeCAD as App, Part, InvoluteGearFeature
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v4.FCStd")
P = d.getObject("Params")
o = [f"Params type {P.TypeId}  in {[q.Name for q in P.InList]}"]
for k in sorted(P.PropertiesList):
    try:
        v = getattr(P, k)
        if hasattr(v, "Value"): v = v.Value
        if isinstance(v, (int, float, str)) and k not in ("Label", "Label2"):
            o.append(f"{k} = {v}")
    except Exception: pass
fr = d.getObject("PendulumFrame").Shape
# frame material under the main motor: sample columns
V = App.Vector
for y in (-25, -35, -45, -55, -65):
    row = []
    for x in (-10, 0, 10, 20, 30):
        zs = [z for z in range(-90, -20) if fr.isInside(V(x, y, z), 0.01, True)]
        row.append(f"{x}:{min(zs) if zs else '-'}")
    o.append(f"y {y}: frame lowest z by x {row}")
ms = d.getObject("MainSlot").Shape
o.append(f"MainSlot vertices z min {min(v.Point.z for v in ms.Vertexes):.1f}; pts with z<-45: {[(round(v.Point.x),round(v.Point.y),round(v.Point.z)) for v in ms.Vertexes if v.Point.z<-40]}")
open(ROOT + "_out.txt", "w").write("\n".join(o))
