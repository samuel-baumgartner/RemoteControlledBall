import json, os, sys, time, zipfile
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, MeshPart, InvoluteGearFeature
import ballgen6 as bg
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
cfg = json.load(open(ROOT + sys.argv[-1]))
path = ROOT + cfg["file"]


def _gui_blob(p):
    """GuiDocument + ShapeAppearance* so headless saveAs does not wipe colours."""
    with zipfile.ZipFile(p) as z:
        return {n: z.read(n) for n in z.namelist()
                if n == "GuiDocument.xml" or n.startswith("ShapeAppearance")}


def _inject_gui(p, gui):
    if not gui:
        return
    tmp = p + ".gui_tmp"
    with zipfile.ZipFile(p) as zin, zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for n in zin.namelist():
            zout.writestr(n, zin.read(n), compress_type=zipfile.ZIP_DEFLATED)
        for n, data in gui.items():
            zout.writestr(n, data, compress_type=zipfile.ZIP_DEFLATED)
    os.replace(tmp, p)


gui = _gui_blob(path)
d = App.openDocument(path)
log = open(ROOT + cfg["out"], "w")
t0 = time.time()
P = d.getObject("Params"); P.swing = 0
for k, (typ, v, *doc) in cfg.get("set", {}).items():
    if k not in P.PropertiesList:
        P.addProperty(typ, k, P.getGroupOfProperty("swing_max"), doc[0] if doc else "")
    P.setExpression(k, None)
    setattr(P, k, v)
if "arm_pack" in P.PropertiesList and int(P.arm_pack) > 0:
    sw = "placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(0; 1; 0); -Params.swing))"
    d.getObject("GCoins").setExpression(".Placement", sw)
for o in d.Objects:
    if hasattr(o, "Kind"):
        o.touch()
d.recompute()
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
log.write(f"invalid {bad}\n")
for n in ("PendulumFrame", "BatteryCase", "GArmPlateR", "WSGearPrint", "CapR", "CapL", "GStriker", "GSwitchA", "GSwitchB"):
    s = d.getObject(n).Shape
    m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.01, AngularDeflection=0.1, Relative=False)
    zero = sum(1 for f in s.Faces if f.Area < 1e-4)
    log.write(f"{n}: {len(s.Solids)} solids, {s.Volume:.1f} mm3, valid {s.isValid()}, zero-area faces {zero}, mesh solid {m.isSolid()} nonmanifold {m.hasNonManifolds()}\n")
    log.flush()
fr = d.getObject("PendulumFrame").Shape
log.write(f"trimmed ∩ cutters {d.getObject('PendulumTrimmed').Shape.common(d.getObject('PendulumCutters').Shape).Volume:.1f}\n")
log.write(f"frame ∩ GSledChannel {fr.common(d.getObject('GSledChannel').Shape).Volume:.1f} | channel {d.getObject('GSledChannel').Shape.Volume:.0f}\n")
for sx in (1, -1):
    C, n, Q, R = bg.stop_geom(bg.P(P), sx)
    th = (P.swing_max.Value if sx > 0 else -bg.swing_neg(bg.P(P)))
    import math
    tang = math.degrees(math.atan2(abs(C[1]), abs(C[0])))
    log.write(f"stop {sx:+d} at {th:.0f} deg: contact (x {C[0]:.1f}, z {C[1]:.1f}), pad bottom (x {R[0]:.1f}, z {R[1]:.1f}), approach {abs(90 - tang - math.degrees(math.atan2(n[1], abs(n[0])))):.1f} deg off the plunger axis\n")
log.write(f"time {time.time() - t0:.0f} s\n")
d.saveAs(path)
_inject_gui(path, gui)
log.write(f"gui restored {len(gui)} files\n")
log.close()
