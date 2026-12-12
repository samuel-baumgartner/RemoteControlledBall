import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/projects/RemoteControlledBall/CAD/generator")
import FreeCAD as App, Part, MeshPart, InvoluteGearFeature
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v4.FCStd")
V = App.Vector
out = []
def w(n, s):
    s = s.common(Part.makeBox(200, 200, 200, V(-100, -100, -100)))
    m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.2, AngularDeflection=0.25)
    m.write(ROOT + "_obs2/" + n + ".stl"); out.append(f"{n} {m.CountFacets} {m.isSolid()}")
Y = 24.0
band = Part.makeBox(300, 2 * Y, 300, V(-150, -Y, -150))
for n in ("HolderCylR", "HolderCylL", "CapR", "CapL"):
    w(n + "_trim", d.getObject(n).Shape.common(band))
for n in ("WSMotor", "GSledBlock", "GSwitchHolderA", "GSwitchHolderB", "GSwitchA", "GSwitchB"):
    w(n, d.getObject(n).Shape)
open(ROOT + "_out.txt", "w").write("\n".join(out))
