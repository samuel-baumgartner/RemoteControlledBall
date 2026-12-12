import json
import math
import sys
import time

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part
import InvoluteGearFeature
import ballgen6 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
cfg = json.load(open(ROOT + "_v6_cfg_a2.json"))
LAY = cfg["layout"]
d = App.openDocument(ROOT + cfg["file"])
P = d.getObject("Params")
log = open(ROOT + "_out_a2.txt", "w")
V = App.Vector
t0 = time.time()

grp = P.getGroupOfProperty("ws_motor_face_y")
NEW = [("ws_layout", "App::PropertyString", "Weight-shift layout: A (spur, motor along y) or A2 (bevel, motor standing)", LAY),
       ("ws_motor_y0", "App::PropertyDistance", "Weight-shift motor back (A) / footprint start (A2) y", 24.5),
       ("ws_depth", "App::PropertyLength", "A: motor axis depth below the axle (sun + pinion pitch radii)", 28.0),
       ("ws_stub_radius", "App::PropertyLength", "Axle stub radius", 4.5),
       ("ws_stub_fit", "App::PropertyLength", "Cradle hub bore play on the stub", 0.25),
       ("ws_hub_wall", "App::PropertyLength", "Cradle hub wall", 2.5),
       ("ws_key_radius", "App::PropertyLength", "Stub D key radius under the fixed gear", 3.75),
       ("ws_side_wall", "App::PropertyLength", "Cradle side wall (its outer face is the end-stop striker)", 2.5),
       ("ws_plate", "App::PropertyLength", "Cradle plate on the motor face", 5.0 if LAY == "A" else 3.0),
       ("ws_front_wall", "App::PropertyLength", "Battery bay front wall (the stub root)", 3.0),
       ("ws_sun_teeth", "App::PropertyInteger", "A: fixed sun gear teeth", 41),
       ("ws_sun_phase", "App::PropertyAngle", "Fixed gear tooth phase", 0.0),
       ("ws_shaft_length", "App::PropertyLength", "Weight-shift motor shaft, cut to this length from the face", 14.5 if LAY == "A" else 10.0),
       ("ws_switch_z", "App::PropertyDistance", "End-stop switch centre on the cradle side face (z at swing 0)", -16.0 if LAY == "A" else -27.0),
       ("ws_switch_y", "App::PropertyDistance", "End-stop switch centre y", 30.0),
       ("ws_cheek_depth", "App::PropertyLength", "A2: cradle cheeks down the motor sides", 20.0),
       ("ws_bevel_gear_teeth", "App::PropertyInteger", "A2: fixed bevel gear teeth", 24),
       ("ws_bevel_pinion_teeth", "App::PropertyInteger", "A2: bevel pinion teeth", 12),
       ("ws_bevel_face", "App::PropertyLength", "A2: bevel face width", 4.0),
       ("ws_bevel_back", "App::PropertyLength", "A2: fixed bevel gear body behind the big end", 3.0),
       ("swing_max_neg", "App::PropertyAngle", "Swing limit towards -x", 90.0)]
for k, typ, doc, v in NEW:
    if k not in P.PropertiesList:
        P.addProperty(typ, k, grp, doc)
    P.setExpression(k, None)
    setattr(P, k, v)
SET = dict(battery_y0=3.0, battery_z0=-41.0, xt60_z=-30.0, ws_gear_width=6.0, ws_hub_radius=6.0, ws_hub_length=3.0,
           swing_max=90.0 if LAY == "A" else 36.0, arm_trim_radius=100.0, ws_gear_phase=0.0)
for k, v in SET.items():
    P.setExpression(k, None)
    setattr(P, k, v)
P.setExpression("ws_gear_y", "ws_motor_y0 + motor_length + ws_plate + 0.5 mm")
if LAY == "A":
    P.setExpression("ws_motor_face_y", "ws_motor_y0 + motor_length")
else:
    P.setExpression("ws_motor_face_y", None)
    P.ws_motor_face_y = 0.0

SW = "placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(0; 1; 0); -Params.swing))"
RZ = "placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(0; 0; 1); 180))"
m = d.getObject("WSMotor")
if LAY == "A":
    m.setExpression(".Placement", SW + " * placement(vector(0 mm; 0 mm; -Params.ws_depth); rotation(vector(0; 1; 0); 180)) * " + RZ)
else:
    m.setExpression(".Placement", SW + " * placement(vector(0 mm; Params.ws_motor_y0 + 21.15 mm; -Params.ws_module * Params.ws_bevel_gear_teeth / 2 - 3.5 mm - Params.ws_plate); rotation(vector(0; 0; 1); 90)) * placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(1; 0; 0); 90)) * " + RZ)
d.getObject("WSMotorShaft").setExpression("Height", "Params.ws_shaft_length")
# Cradle solid is built at swing 0; this Placement orbits it with the motor (keeps the swing slider snappy)
d.getObject("BatteryCase").setExpression(".Placement", SW)

gp = d.getObject("WSGearProfile")
teeth = d.getObject("WSGearTeeth")
log.write(f"WSGearTeeth DirMode {getattr(teeth, 'DirMode', None)} Dir {getattr(teeth, 'Dir', None)}\n")
if LAY == "A":
    gp.setExpression(".Placement", SW + " * placement(vector(0 mm; Params.ws_gear_y; -Params.ws_depth); rotation(vector(0; 1; 0); Params.ws_gear_phase - Params.swing * Params.ws_sun_teeth / Params.ws_gear_teeth) * rotation(vector(1; 0; 0); -90))")
    gp.setExpression("Modules", "Params.ws_module")
    teeth.setExpression("LengthFwd", "Params.ws_gear_width")
    teeth.Dir = V(0, 1, 0)
else:
    gp.setExpression(".Placement", SW + " * placement(vector(0 mm; Params.ws_motor_y0 + 21.15 mm; -Params.ws_module * Params.ws_bevel_gear_teeth / 2 - 2.8 mm); rotation(vector(0; 0; 1); 0))")
    gp.setExpression("Modules", "Params.ws_module / 2")
    teeth.setExpression("LengthFwd", "1.5 mm")
    teeth.DirMode = "Normal"

b = d.getObject("Battery")
b.setExpression("Length", "Params.battery_width")
b.setExpression("Width", "Params.battery_height")
b.setExpression("Height", "Params.battery_length")
b.setExpression(".Placement", "placement(vector(-Params.battery_width / 2; Params.battery_y0; Params.battery_z0); rotation(vector(0; 0; 1); 0))")

for n, lab in (("GArmPlateR", "WSFixedGear"), ("GArmPlateL", "unused_ArmPlateL"), ("GCoins", "unused_Coins"),
               ("GSwitchHolderA", "unused_SwitchHolderA"), ("GSwitchHolderB", "unused_SwitchHolderB"),
               ("BatteryCase", "WSCradle"), ("WSGearPrint", "WSPinion")):
    d.getObject(n).Label = lab

P.swing = 0
for o in d.Objects:
    if hasattr(o, "Kind"):
        o.touch()
d.recompute()
log.write(f"recompute {time.time() - t0:.0f} s\n"); log.flush()

p = bg.P(P)
g = bg.ws_geom(p)
fixed = d.getObject("GArmPlateR").Shape
pin0 = d.getObject("WSGearPrint").Shape
if LAY == "A":
    ax_c, ax_d = V(0, 0, -g["d"]), V(0, 1, 0)
    ratio = g["zs"] / p.ws_gear_teeth
    period = 360.0 / p.ws_gear_teeth
else:
    ax_c, ax_d = V(0, g["yc"], 0), V(0, 0, 1)
    ratio = g["zg"] / g["zp"]
    period = 360.0 / g["zp"]


def pin_at(delta, sw):
    s = pin0.copy()
    s.rotate(ax_c, ax_d, delta)
    s.rotate(V(0, 0, 0), V(0, 1, 0), -sw)
    return s


def ov(s):
    try:
        return s.common(fixed).Volume
    except Exception:
        return -1


best = min(((ov(pin_at(k * period / 24, 0)), k * period / 24) for k in range(24)))
lo = best[1]
best = min(((ov(pin_at(lo + k * period / 96 - period / 48, 0)), lo + k * period / 96 - period / 48) for k in range(5)))
log.write(f"phase search: best overlap {best[0]:.3f} at delta {best[1]:.2f} deg (period {period:.1f})\n")
for sgn in (1, -1):
    vs = [ov(pin_at(best[1] + sgn * sw * ratio * (-1 if LAY == "A" else 1), sw)) for sw in (20, -45)]
    log.write(f"  sign {sgn}: overlap at swing 20 / -45: {vs[0]:.3f} / {vs[1]:.3f}\n")
P.ws_gear_phase = best[1]
d.recompute()
for sw in (0, 30, -60):
    P.swing = sw
    d.recompute()
    log.write(f"swing {sw}: pinion x fixed gear {ov(d.getObject('WSGearPrint').Shape):.3f} mm3\n")
P.swing = 0
d.recompute()
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
log.write(f"invalid {bad}\n")
for n in ("PendulumFrame", "BatteryCase", "GArmPlateR", "WSGearPrint", "WSMotor", "Battery", "GSwitchA", "GSwitchB"):
    s = d.getObject(n).Shape
    bb = s.BoundBox
    log.write(f"{n}: {len(s.Solids)} solids, {s.Volume:.0f} mm3, valid {s.isValid()} bb ({bb.XMin:.1f},{bb.YMin:.1f},{bb.ZMin:.1f})-({bb.XMax:.1f},{bb.YMax:.1f},{bb.ZMax:.1f})\n")
log.write(f"time {time.time() - t0:.0f} s\n")
d.saveAs(ROOT + cfg["file"])
log.close()
