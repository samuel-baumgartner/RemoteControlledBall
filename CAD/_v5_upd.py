import json
import sys
import time

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part
import InvoluteGearFeature
import ballgen5 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v5.FCStd")
P = d.getObject("Params")
log = open(ROOT + "_out.txt", "w")
t0 = time.time()
upd = json.load(open(ROOT + "_upd.json"))
grp = P.getGroupOfProperty("main_winder_height")
for k, typ, doc, v in upd.pop("_new", []):
    if k not in P.PropertiesList:
        P.addProperty(typ, k, grp, doc)
    setattr(P, k, v)
for k, v in upd.items():
    P.setExpression(k, None)
    setattr(P, k, v)
P.swing = 0
for o in d.Objects:
    if hasattr(o, "Kind"):
        o.touch()
d.recompute()
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
log.write(f"invalid {bad}\n")
for n in ("PendulumFrame", "BatteryCase", "GArmPlateR", "GArmPlateL", "CapR", "CapL", "GStriker", "GSwitchHolderA"):
    s = d.getObject(n).Shape
    log.write(f"{n}: {len(s.Solids)} solids, {s.Volume:.0f} mm3, valid {s.isValid()}\n")
log.write(f"time {time.time() - t0:.0f} s\n")
d.saveAs(ROOT + "Ball_v5.FCStd")
log.close()
