import re
import sys

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part
import InvoluteGearFeature
import ballgen4 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v4.FCStd")
P = d.getObject("Params")
log = open(ROOT + "_out.txt", "w")


def add(t, name, group, doc, value=None, expr=None):
    if name not in P.PropertiesList:
        P.addProperty(t, name, group, doc)
    if expr is not None:
        P.setExpression(name, expr)
    elif value is not None:
        setattr(P, name, value)


add("App::PropertyAngle", "swing", "Swing", "Arm angle about the ball centre (0 = hanging straight down, + towards +x)", 0.0)
add("App::PropertyAngle", "swing_max", "Swing", "End-stop angle both ways", 90.0)
add("App::PropertyLength", "swing_gap", "Swing", "Clearance between the swing arm's sweep and the frame", 0.6)
add("App::PropertyLength", "ws_pocket_wall", "Swing", "Walls of the weight-shift motor pocket", 3.0)
add("App::PropertyDistance", "arm_y0", "Swing", "Back face of the swing arm", expr="Params.ws_motor_face_y + 3 mm")
add("App::PropertyLength", "arm_wall", "Swing", "Swing arm walls (battery pocket, coin slots); also the ballast tube wall", 1.6)
add("App::PropertyLength", "arm_hub_radius", "Swing", "Arm hub around the coupler socket", 11.0)
add("App::PropertyLength", "coupler_fit", "Swing", "Gap around the coupler teeth in the arm socket", 0.15)
add("App::PropertyLength", "arm_trim_radius", "Swing", "Arm stays inside this sphere: clears the ring gear at any swing",
    expr="sqrt((Params.ring_pitch_radius - Params.module_size - Params.rotation_gap) ^ 2 + (Params.ring_x - Params.rotation_gap) ^ 2) - 0.3 mm")
add("App::PropertyDistance", "battery_y0", "Swing", "Battery back face (arm frame)", expr="Params.arm_y0 + Params.arm_wall + Params.battery_fit")
add("App::PropertyDistance", "battery_z0", "Swing", "Battery bottom (arm frame): pocket corners on arm_trim_radius",
    expr="-sqrt(Params.arm_trim_radius ^ 2 - (Params.battery_length / 2 + Params.battery_fit + Params.arm_wall) ^ 2 - "
         "(Params.battery_y0 + Params.battery_height + Params.battery_fit + Params.arm_wall) ^ 2) + Params.arm_wall + Params.battery_fit")
add("App::PropertyInteger", "ballast_coins", "Ballast", "5 CHF coins in the fixed ballast tube (more: lower centre of mass, less lean)", 6)
add("App::PropertyInteger", "ballast_max", "Ballast", "Ballast tube capacity", 12)
add("App::PropertyDistance", "ballast_y", "Ballast", "Ballast tube axis y", 5.0)
add("App::PropertyLength", "ballast_window", "Ballast", "Height of the loading window above a full stack", 10.0)

vals = dict(ws_motor_face_y=26.0, ws_gear_y=34.5, ws_gear_width=8.0, ws_hub_length=3.0, ws_hub_radius=10.0, ws_gear_phase=0.0,
            coin_layers=3, side_winder_x=55.0, side_winder_height=12.0)
for k, v in vals.items():
    setattr(P, k, v)


def expr(obj, path, e):
    o = d.getObject(obj)
    o.setExpression(path, e)


def set_base(obj, x=None, y=None, z=None):
    o = d.getObject(obj)
    pl = o.Placement
    b = pl.Base
    if x is not None: b.x = x
    if y is not None: b.y = y
    if z is not None: b.z = z
    pl.Base = b
    o.Placement = pl


# weight-shift motor: on the axle, face at +ws_motor_face_y, shaft along +y (modelled as before, turned 180 deg about z)
for n in ("WSMotorBody", "WSMotorBoss", "WSMotorShaft", "WSMotorConn"):
    o = d.getObject(n)
    for path in (".Placement.Base.x", ".Placement.Base.z", "Height"):
        o.setExpression(path, None)
expr("WSMotorBody", ".Placement.Base.y", "-Params.ws_motor_face_y")
set_base("WSMotorBody", x=-21.15, z=-21.15); d.getObject("WSMotorBody").Height = 42.3
for n in ("WSMotorBoss", "WSMotorShaft"):
    expr(n, ".Placement.Base.y", "-Params.ws_motor_face_y - Height")
    set_base(n, x=0, z=0)
d.getObject("WSMotorBoss").Height = 2.5
d.getObject("WSMotorShaft").Height = 23.5
expr("WSMotorConn", ".Placement.Base.y", "-Params.ws_motor_face_y + Params.motor_length - 9.4 mm")
set_base("WSMotorConn", x=-8.1, z=21.15); d.getObject("WSMotorConn").Height = 8.0
expr("WSMotor", ".Placement", "placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(0; 0; 1); 180))")

# arm trim spheres about the ball centre
for n in ("Travel0", "Travel1"):
    d.getObject(n).setExpression(".Placement.Base.x", None)
    set_base(n, x=0)
expr("Travel0", "Radius", "Params.arm_trim_radius")
log.write(f"Travel1 radius expr {[e for e in d.getObject('Travel1').ExpressionEngine]}\n")

# battery on edge in the arm, turned with the swing
b = d.getObject("Battery")
for path in (".Placement.Base.x", ".Placement.Base.y", ".Placement.Base.z"):
    b.setExpression(path, None)
b.setExpression("Width", "Params.battery_height")
b.setExpression("Height", "Params.battery_width")
b.setExpression(".Placement", "placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(0; 1; 0); -Params.swing)) * "
                "placement(vector(-Params.battery_length / 2; Params.battery_y0; Params.battery_z0); rotation(vector(0; 0; 1); 0))")

# coupler on the shaft, turned with the swing
expr("WSGearProfile", ".Placement", "placement(vector(0 mm; Params.ws_gear_y; 0 mm); rotation(vector(0; 1; 0); "
     "Params.ws_gear_phase - Params.swing) * rotation(vector(1; 0; 0); -90))")
g = d.getObject("WSGearPrint")
g.setExpression(".Placement", None)
g.Placement = App.Placement()

# new top-level ballast coins
if not d.getObject("GBallast"):
    bg.make(d, "GBallast", "Ballast", P, "BallastCoins")

labels = dict(GSledBlock="WSMotorPocket", GSledChannel="FrameKeepOuts", GRack="BallastTube", GWebSled="BallastGusset",
              GEndstopCuts="WSConnectorSlot", GStriker="BallastSpacer", BatteryCase="SwingArm", GCaseOuter="ArmOuter",
              GCaseCavity="ArmCavity", GCaseSnap="ArmSnaps", CaseCut="ArmCut", CaseWithSnap="ArmWithSnaps",
              WSGearPrint="ArmCoupler", WSGearBody="ArmCouplerBody", WSGearTeeth="ArmCouplerTeeth", GWSHub="ArmCouplerFlange",
              GWSBore="ArmCouplerBore", WSGearProfile="ArmCouplerProfile", Travel0="ArmTrimSphere", Travel1="ArmBallSphere",
              GCoins="ArmCoins", GSwitchHolderA="EndstopHolderA", GSwitchHolderB="EndstopHolderB")
for k, v in labels.items():
    o = d.getObject(k)
    if o:
        o.Label = v

# obsolete parameters
gone = ["shift", "shift_max", "ws_tilt", "ws_axis_z", "ws_rack_teeth", "sled_top_z", "sled_wall", "carriage_bridge_thickness",
        "motor_plate_thickness", "motor_plate_fillet", "case_center_z", "case_wall", "coin_shelf", "endstop_y", "endstop_lip",
        "endstop_overtravel", "endstop_back_wall", "endstop_wall", "holder_arm_length", "holder_arm_thickness", "holder_arm_width",
        "holder_bay", "holder_bump", "holder_floor", "holder_wing", "striker_barb", "striker_fit", "striker_foot_depth",
        "striker_foot_length", "striker_foot_width", "striker_thickness", "striker_width", "xt60_angle", "side_winder_z"]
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
for n in ("sled_gap", "gear_backlash", "stepdown_s", "stepdown_d", "stepdown_tilt", "battery_tongue_length", "battery_tongue_width",
          "battery_snap", "latch_hook_depth"):
    log.write(f"{n} = {getattr(P, n, None)}\n")
d.recompute()
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
log.write(f"invalid {bad}\n")
for n in bad:
    o = d.getObject(n)
    log.write(f"  {n}: {o.State} {getattr(o, 'Kind', '')}\n")
d.saveAs(ROOT + "Ball_v4.FCStd")
log.close()
