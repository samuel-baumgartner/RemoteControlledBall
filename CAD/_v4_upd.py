import sys, json
sys.path.append("/app/freecad/Mod/PartDesign"); sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, InvoluteGearFeature, ballgen4 as bg
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v4.FCStd")
P = d.getObject("Params")
for k, v in json.load(open(ROOT + "_upd.json")).items():
    setattr(P, k, v)
for o in d.Objects:
    if hasattr(o, "Kind"):
        o.touch()
d.recompute()
o = open(ROOT + "_out.txt", "w")
bad = [(x.Name, x.State) for x in d.Objects if "Invalid" in x.State or "Error" in x.State]
o.write(f"invalid {bad}\n")
for n in ("PendulumFrame", "SwingArm", "BatteryCase", "WSGearPrint", "WSMotor", "Battery"):
    x = d.getObject(n)
    if x: o.write(f"{n} valid={x.Shape.isValid()} vol={x.Shape.Volume:.0f} bb={x.Shape.BoundBox}\n")
d.save()
o.close()
