"""Add the end-stop switch leg / wire bay parameters to Ball_v5 and Ball_v3_1, recompute and save."""
import importlib, re, shutil, sys, time
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, InvoluteGearFeature

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
log = open(ROOT + "_sw_apply_out.txt", "w")
L = "App::PropertyLength"
NEW = [
    ("switch_pin_pitch", "Tact switch leg rows centre to centre; the legs stand just outside two opposite body faces", 6.5),
    ("switch_pin_spacing", "Tact switch legs along a row, centre to centre", 4.5),
    ("switch_leg_clear", "Holder clearance around the switch legs", 0.5),
    ("switch_joint_room", "Room beside each leg row in the wire bay for a solder joint with heat-shrink", 1.6),
    ("switch_rib", "Width of the rib behind the switch that backs its body (between the leg rows)", 3.2),
    ("switch_bay", "Wire bay depth behind the switch body (legs + solder joints)", 6.0),
]
stamp = time.strftime("%Y%m%d-%H%M%S")
for fn, mod in (("Ball_v5.FCStd", "ballgen5"), ("Ball_v3_1.FCStd", "ballgen31")):
    t0 = time.time()
    bg = importlib.import_module(mod)
    shutil.copy2(ROOT + fn, ROOT + f"backups/{fn[:-6]}.before-switch-bay-{stamp}.FCStd")
    d = App.openDocument(ROOT + fn)
    P = d.getObject("Params")
    grp = P.getGroupOfProperty("switch_size")
    for n, doc, v in NEW:
        if n not in P.PropertiesList:
            P.addProperty(L, n, grp, doc)
        P.setExpression(n, None)
        setattr(P, n, v)
    P.setDocumentationOfProperty("switch_pin_length", "Switch legs beyond the body")
    if "holder_bay" in P.PropertiesList:
        src = open(bg.__file__).read()
        refs = [o.Name for o in d.Objects for _, e in o.ExpressionEngine if "holder_bay" in e]
        if "p.holder_bay" not in src and not refs:
            P.removeProperty("holder_bay")
            log.write(f"{fn}: removed holder_bay (now switch_bay)\n")
    for o in d.Objects:
        if hasattr(o, "Kind"):
            o.touch()
    d.recompute()
    bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
    log.write(f"{fn}: invalid {bad}\n")
    for n in ("GSwitchHolderA", "GSwitchHolderB", "GSwitchA", "GSwitchB", "PendulumFrame", "GRack"):
        o = d.getObject(n)
        if o:
            s = o.Shape
            log.write(f"  {n}: {len(s.Solids)} solids, {s.Volume:.0f} mm3, valid {s.isValid()}, bb {s.BoundBox}\n")
    d.save()
    App.closeDocument(d.Name)
    log.write(f"  saved, {time.time() - t0:.0f} s\n")
    log.flush()
log.close()
