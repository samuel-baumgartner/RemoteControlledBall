import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/projects/RemoteControlledBall/CAD/generator")
import FreeCAD as App, Part, MeshPart, InvoluteGearFeature
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v4.FCStd")
names = """HolderCylR HolderCylL CapR CapL SideMotorR SideMotorL GSideExtR GSideExtL HousingSweepR HousingSweepL
Spine SpineFlareR SpineFlareL MainHolderBox MainMotor MainGear GPinionPass MainGearPass GWebMain GElectronicsTrays
GBoard_cnc GBoard_steck GBoard_stepdown GFree_cnc GFree_steck GFree_stepdown GCableRibs GMainLatchHooks RingSweep GJointSweep""".split()
out = [str(d.getObject("Pendulum").Placement)]
for n in names:
    s = d.getObject(n).Shape.copy()
    s = s.common(Part.makeBox(200, 200, 200, App.Vector(-100, -100, -100)))
    m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.2, AngularDeflection=0.25)
    m.write(ROOT + "_obs/" + n + ".stl")
    out.append(f"{n} {m.CountFacets} closed={m.isSolid()}")
open(ROOT + "_out.txt", "w").write("\n".join(out))
