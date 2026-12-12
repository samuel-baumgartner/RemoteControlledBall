import sys
sys.path.append("/app/freecad/Mod/PartDesign"); sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, InvoluteGearFeature, ballgen31 as bg
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v3_1.FCStd"); P = d.getObject("Params")
o = open(ROOT + "_v31_out.txt", "w")
for k, v in [a.split("=") for a in SETS]:
    cur = getattr(P, k)
    setattr(P, k, int(v) if isinstance(cur, int) else float(v))
    o.write(f"{k} = {getattr(P, k)}\n")
for ob in d.Objects:
    if hasattr(ob, "Kind"): ob.touch()
d.recompute()
bad = [ob.Name for ob in d.Objects if "Invalid" in ob.State or "Error" in ob.State]
o.write(f"invalid {bad}\n")
d.save()
o.close()
