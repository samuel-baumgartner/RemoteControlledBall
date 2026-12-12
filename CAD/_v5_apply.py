import re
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


def add(t, name, group, doc, value=None, expr=None):
    if name not in P.PropertiesList:
        P.addProperty(t, name, group, doc)
    if expr is not None:
        P.setExpression(name, expr)
    elif value is not None:
        P.setExpression(name, None)
        setattr(P, name, value)


L, D, I = "App::PropertyLength", "App::PropertyDistance", "App::PropertyInteger"
add(L, "arm_coin_diameter", "Swing", "Arm coins: 10 Rp (19.15 x 1.45 mm, 3.0 g)", 19.15)
add(L, "arm_coin_thickness", "Swing", "Arm coin thickness", 1.45)
add(L, "arm_coin_fit", "Swing", "Radial play of the arm coins in their tubes", 0.3)
add(L, "arm_tube_wall", "Swing", "Arm coin tube wall", 1.2)
add(D, "arm_tube0_y", "Swing", "Deep coin tube axis y (arm frame)", 36.0)
add(D, "arm_tube0_z", "Swing", "Deep coin tube axis z (arm frame, swing 0)", -50.0)
add(D, "arm_tube1_y", "Swing", "Upper coin tube axis y", 52.0)
add(D, "arm_tube1_z", "Swing", "Upper coin tube axis z", -35.0)
add(L, "arm_body_half", "Swing", "Half length of the arm body along x (end plates outside)", 29.3)
add(L, "arm_cup_depth", "Swing", "How far the deep tube continues into each end plate's cup", 4.4)
add(L, "arm_plate_thickness", "Swing", "Arm end plates and cup end walls", 1.6)
add(D, "arm_top_z", "Swing", "Arm top face (lands on the end-stop holders at swing_max)", -16.5)
add(L, "arm_top_length", "Swing", "Top plate length along y from arm_y0", 8.0)
add(D, "arm_screw0_y", "Swing", "End plate screw 0 y", 32.0)
add(D, "arm_screw0_z", "Swing", "End plate screw 0 z", -24.0)
add(D, "arm_screw1_y", "Swing", "End plate screw 1 y", 40.0)
add(D, "arm_screw1_z", "Swing", "End plate screw 1 z", -21.0)
add(L, "arm_screw_pilot", "Swing", "Pilot hole for the M3 thread-forming plate screws", 2.5)
add(L, "arm_screw_clear", "Swing", "Clearance hole in the end plates", 3.4)
add(L, "arm_screw_depth", "Swing", "Pilot hole depth", 12.0)
add(L, "arm_screw_head", "Swing", "Screw head diameter (keep-out)", 5.6)
add(L, "arm_screw_head_height", "Swing", "Screw head height (keep-out)", 2.2)
add(L, "bay_wall", "Battery", "Battery bay walls; also the back ballast tube wall", 1.6)
add(D, "battery_y0", "Battery", "Battery back side y (lying flat in the bay)", -10.0)
add(D, "battery_z0", "Battery", "Battery bottom z (in the bay)", -52.9)
add(D, "back_y", "Ballast", "Back ballast tube axis y (under the main motor)", -35.0)
add(D, "back_z", "Ballast", "Back ballast tube axis z", -53.0)
add(D, "back_x0", "Ballast", "Back ballast tube closed end x", -8.0)
add(L, "back_plug", "Ballast", "Room for the plug above a full stack", 3.0)
add(I, "ballast_max", "Ballast", "Back tube capacity (5 CHF)", 13)
add(I, "ballast_coins", "Ballast", "5 CHF coins in the back tube (more: deeper centre of mass, less lean)", 2)

b = d.getObject("Battery")
for path in (".Placement.Base.x", ".Placement.Base.y", ".Placement.Base.z"):
    b.setExpression(path, None)
b.setExpression("Length", "Params.battery_length")
b.setExpression("Width", "Params.battery_width")
b.setExpression("Height", "Params.battery_height")
b.setExpression(".Placement", "placement(vector(-Params.battery_length / 2; Params.battery_y0; Params.battery_z0); "
                "rotation(vector(0; 0; 1); 0))")

for n, k, lab in (("GArmPlateR", "ArmPlateR", "ArmEndPlateR (+x, screwed)"), ("GArmPlateL", "ArmPlateL", "ArmEndPlateL (-x, screwed)")):
    if not d.getObject(n):
        bg.make(d, n, k, P, lab)

labels = dict(GRack="BatteryBay + BackTube", GWebSled="BatteryBayWeb", GStriker="BackTubePlug", GBallast="BackCoins (5 CHF)",
              GCoins="ArmCoins (10 Rp)", GXT60="XT60 battery plug pair (beside the bay)", BatteryCase="SwingArm",
              Battery="Battery (fixed, flat in the bay)", GExtPocketR="Cap cutter R (flange pocket + arm keep-out)",
              GExtPocketL="Cap cutter L (flange pocket + arm keep-out)", GMainLatchHooks="Main latch hooks + battery snap",
              WSMotor="Stepper motor weight shift (on the axle, carries the arm)")
for k, v in labels.items():
    o = d.getObject(k)
    if o:
        o.Label = v

gone = ["ballast_y", "ballast_window", "coin_layers", "arm_wall"]
src = open(bg.__file__).read()
used = set(re.findall(r"\bp\.(\w+)", src))
refs = set()
for o in d.Objects:
    for path, e in o.ExpressionEngine:
        refs |= set(re.findall(r"Params\.(\w+)", e))
for n in gone:
    if n in used or n in refs:
        log.write(f"KEEP {n} (still used)\n")
        continue
    if n in P.PropertiesList:
        P.removeProperty(n)
missing = sorted(n for n in used | refs if n not in P.PropertiesList)
log.write(f"missing params {missing}\n")
P.swing = 0
d.recompute()
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
log.write(f"invalid {bad}\n")
for n in bad:
    o = d.getObject(n)
    log.write(f"  {n}: {o.State} {getattr(o, 'Kind', '')}\n")
log.write(f"time {time.time() - t0:.0f} s\n")
d.saveAs(ROOT + "Ball_v5.FCStd")
log.close()
