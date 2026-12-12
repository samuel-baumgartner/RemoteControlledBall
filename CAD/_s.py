import sys
sys.path.append("/app/freecad/Mod/PartDesign"); sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, InvoluteGearFeature, ballgen3 as bg
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_ringgear_v3.FCStd")
P = d.getObject("Params")
o = open(ROOT + "_out.txt", "w")
for prop in P.PropertiesList:
    g = P.getGroupOfProperty(prop)
    if g in ("Electronics", "Endstops", "Cables", "Fits", "Snaps"):
        o.write(f"{g!r} {prop} = {getattr(P, prop)}\n")
p = bg.P(P)
o.write(f"frame_refs {bg.frame_refs(p)}\n")
for n in ("GBoard_cnc","GBoard_steck","GBoard_stepdown","GElectronicsTrays","GCableRibs","GSledBlock","MainHolderBox","PendulumFrame","GFree_stepdown"):
    b = d.getObject(n).Shape.BoundBox; o.write(f"{n} {b}\n")
o.write(f"steck_stand {bg.steck_stand(p).BoundBox}\nstepdown {bg.stepdown_stand(p).BoundBox}\ncnc {bg.cnc_stand(p).BoundBox}\nesp {bg.esp_mount(p).BoundBox}\n")
o.close()
