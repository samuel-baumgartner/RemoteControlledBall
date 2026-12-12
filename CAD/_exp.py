import sys
sys.path.append("/app/freecad/Mod/PartDesign"); sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, Mesh, MeshPart, InvoluteGearFeature, ballgen3 as bg
V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_ringgear_v3.FCStd"); g = d.getObject
o = open(ROOT + "_out.txt", "w")
for n, fn in (("PendulumFrame", "pendulum_frame"), ("BatteryCase", "carriage")):
    m = MeshPart.meshFromShape(Shape=g(n).Shape, LinearDeflection=0.01, AngularDeflection=0.1, Relative=False)
    m.transform(App.Placement(V(), App.Rotation(V(1, 0, 0), V(0, 0, 1))).toMatrix())
    b = m.BoundBox; m.translate(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, -b.ZMin)
    m.write(ROOT + "print_v3/" + fn + ".stl")
    ov = sum(fc.Area for fc in m.Facets if fc.Normal.z < -0.72 and min(q[2] for q in fc.Points) > 0.3)
    o.write(f"{fn}: solid {m.isSolid()} nonmanifold {m.hasNonManifolds()} parts {m.countComponents()} overhang {ov:.0f} mm2\n")
o.close()
