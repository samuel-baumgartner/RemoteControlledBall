import re
import sys

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part
import InvoluteGearFeature
import ballgen31 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v3_1.FCStd")
P = d.getObject("Params")
log = open(ROOT + "_v31_out.txt", "w")


def add(t, name, group, doc, value=None, expr=None):
    if name not in P.PropertiesList:
        P.addProperty(t, name, group, doc)
    if expr is not None:
        P.setExpression(name, expr)
    elif value is not None:
        setattr(P, name, value)


G = "Weight-shift v3.1"
add("App::PropertyAngle", "ws_angle", G, "Weight-shift motor axis direction about the axle (from +y towards +z; 0 = level, -90 = straight down)", -18.0)
add("App::PropertyLength", "carriage_wall", G, "Carriage side walls along the motor's flat x faces", 2.4)
add("App::PropertyLength", "carriage_tongue_length", G, "Snap tongues in the side walls (hook over the motor's back face)", 16.0)
add("App::PropertyLength", "guide_gap", G, "Running gap between the carriage (and switch holders) and the rack beam", 0.3)
add("App::PropertyLength", "guide_v", G, "Depth of the 45 deg V guide ridges / grooves on the beam's top and bottom faces", 1.2)
add("App::PropertyLength", "rack_r0", G, "Rack beam inner face, distance from the axle (motor frame rho)", 38.0)
add("App::PropertyDistance", "rack_t0", G, "Rack beam bottom face (motor frame tau, along the circle)", -39.5)
add("App::PropertyDistance", "rack_t1", G, "Rack beam top face (motor frame tau)", -28.5)
add("App::PropertyDistance", "arm_t0", G, "Carriage bottom arm underside (motor frame tau)", -44.5)
add("App::PropertyLength", "rack_fin_thickness", G, "Radial fin carrying the rack beam", 4.0)
add("App::PropertyInteger", "carriage_coins", G, "5 CHF coins in the carriage tube (ride with the stepper)", 10)
add("App::PropertyDistance", "coin_rho", G, "Coin tube axis, motor frame rho", 31.0)
add("App::PropertyDistance", "coin_tau", G, "Coin tube axis, motor frame tau", -58.0)
add("App::PropertyLength", "coin_tube_wall", G, "Coin tube wall", 1.6)
add("App::PropertyAngle", "coin_gate_angle", G, "Width of the coin tube's gate tongue (around the tube)", 50.0)
add("App::PropertyLength", "coin_gate_length", G, "Gate tongue length along x", 12.0)
add("App::PropertyLength", "coin_gate_lip", G, "Gate lip height over the coins", 1.0)
add("App::PropertyLength", "coin_gate_lip_x", G, "Gate lip length along x (in front of the first coin)", 1.6)
add("App::PropertyAngle", "battery_tilt", "Battery", "Fixed battery tray turned from straight down towards -y about the axle", 24.0)
add("App::PropertyLength", "tray_web_thickness", "Battery", "Web from the spine to the battery tray", 5.0)

vals = dict(ws_axis_z=-55.0, ws_motor_face_y=-22.0, ws_gear_y=-38.0, ws_gear_phase=29.5, ws_rack_teeth=24, shift_max=28.0,
            main_tilt=18.0, case_center_z=-64.0, case_wall=1.8, coin_layers=2)
for k, v in vals.items():
    setattr(P, k, v)
P.setDocumentationOfProperty("ws_axis_z", "Weight-shift motor axis: minus its distance from the axle (motor frame z = -rho)")
P.setDocumentationOfProperty("ws_motor_face_y", "Weight-shift motor face, motor frame tau (along the circle; the shaft points to -tau)")
P.setDocumentationOfProperty("ws_gear_y", "Weight-shift gear's toothed face, motor frame tau")
P.setDocumentationOfProperty("case_center_z", "Battery centre in the tray frame (straight down before battery_tilt)")
P.setDocumentationOfProperty("coin_layers", "Ballast layers under the fixed battery (2 coins per layer)")
P.setDocumentationOfProperty("case_wall", "Battery tray walls")


def expr(obj, path, e):
    d.getObject(obj).setExpression(path, e)


rot = "placement(vector(0 mm; 0 mm; 0 mm); rotation(vector(1; 0; 0); 90 deg + Params.ws_angle))"
expr("WSMotor", ".Placement", rot)
expr("WSGearPrint", ".Placement", rot)
expr("WSGearProfile", ".Placement", "placement(vector(Params.shift; Params.ws_gear_y; Params.ws_axis_z); rotation(vector(0; 1; 0); "
     "Params.ws_gear_phase - Params.shift / (Params.ws_module * Params.ws_gear_teeth / 2) * 57.29577951 deg) * rotation(vector(1; 0; 0); -90))")
# connector on the motor's -x face at its back end
c = d.getObject("WSMotorConn")
c.setExpression("Height", None)
c.Length, c.Width, c.Height = 8.0, 9.4, 16.2
expr("WSMotorConn", ".Placement.Base.x", "Params.shift - 29.15 mm")
expr("WSMotorConn", ".Placement.Base.z", "Params.ws_axis_z - 8.1 mm")
d.getObject("WSMotor").Label = "Stepper motor weight shift (rides on the carriage, shaft along the circle)"

# battery: fixed, generated in the tilted tray
old = d.getObject("Battery")
if old and old.TypeId == "Part::Box":
    d.removeObject("Battery")
pend = d.getObject("Pendulum")
for name, kind, label in (("GBattery", "BatteryModel", "Battery (fixed in the tray)"),
                          ("GBallast", "Ballast", "5 CHF coins (fixed ballast under the battery)"),
                          ("GTraySnap", "TraySnap", "Battery tray snap bump")):
    if not d.getObject(name):
        o = bg.make(d, name, kind, P, label)
        pend.addObject(o)
pf = d.getObject("PendulumFrame")
if d.getObject("GTraySnap") not in pf.Shapes:
    pf.Shapes = pf.Shapes + [d.getObject("GTraySnap")]

kinds = dict(GSledBlock=("Tray", "Battery tray (fixed, part of the frame)"),
             GWebSled=("WebTray", "Web spine to battery tray"),
             GRack=("RackBeam", "Rack beam + fin (static, part of the frame)"),
             GSledChannel=("TrayCavity", "Battery tray cavity (battery pocket, ballast compartment, snap tongue slits)"),
             GCaseOuter=("CarriageOuter", "Carriage outer (motor plate + side walls, shoe, bottom arm, C back, coin tube)"),
             GCaseCavity=("CarriageCavity", "Carriage cavity (boss hole, motor space, connector window, tongue slits, coin bore, ring relief)"),
             GCaseSnap=("CarriageSnaps", "Carriage snap hooks + coin gate lip"))
for n, (k, lab) in kinds.items():
    o = d.getObject(n)
    o.Kind = k
    o.Label = lab
labels = dict(BatteryCase="Carriage: weight-shift motor + coin tube, rides on the rack beam (trimmed to travel space)",
              CaseCut="Carriage untrimmed", CaseWithSnap="Carriage with snaps", GCoins="5 CHF coins (in the carriage tube)",
              WSGearPrint="Weight-shift gear (printed, rolls on the static rack beam)",
              GSwitchHolderA="Switch holder A (+x, clips on the beam end)", GSwitchHolderB="Switch holder B (-x, clips on the beam end)",
              GSwitchA="End-stop switch +x (6x6 tact)", GSwitchB="End-stop switch -x (6x6 tact)",
              GCableRibs="Cable raceways, winders and XT60 cradle", GCableCuts="Cable raceway chambers")
for k, v in labels.items():
    o = d.getObject(k)
    if o:
        o.Label = v

# obsolete: end-stop floor cuts and the striker
cut = d.getObject("PendulumCutters")
ec = d.getObject("GEndstopCuts")
if ec:
    cut.Shapes = [s for s in cut.Shapes if s.Name != "GEndstopCuts"]
    d.removeObject("GEndstopCuts")
if d.getObject("GStriker"):
    d.removeObject("GStriker")

gone = ["ws_tilt", "sled_top_z", "sled_wall", "sled_gap", "carriage_bridge_thickness", "motor_plate_fillet", "endstop_y",
        "endstop_lip", "endstop_back_wall", "holder_arm_length", "holder_arm_thickness", "holder_arm_width", "holder_floor",
        "holder_wing", "striker_barb", "striker_fit", "striker_foot_depth", "striker_foot_length", "striker_foot_width",
        "striker_thickness", "striker_width", "latch_length", "latch_tongue_width", "latch_tongue_thickness"]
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
d.recompute()
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
log.write(f"invalid {bad}\n")
for n in bad:
    o = d.getObject(n)
    log.write(f"  {n}: {o.State} {getattr(o, 'Kind', '')}\n")
for n in ("PendulumFrame", "BatteryCase", "GRack", "GSledBlock", "GCoins", "GBallast", "GBattery", "WSMotor", "WSGearPrint",
          "GSwitchHolderA", "GSwitchA", "GElectronicsTrays"):
    o = d.getObject(n)
    s = o.Shape
    bb = s.BoundBox
    log.write(f"{n:18s} vol {s.Volume:9.0f} valid {s.isValid()} solids {len(s.Solids)} x {bb.XMin:.1f}..{bb.XMax:.1f} "
              f"y {bb.YMin:.1f}..{bb.YMax:.1f} z {bb.ZMin:.1f}..{bb.ZMax:.1f}\n")
d.saveAs(ROOT + "Ball_v3_1.FCStd")
log.close()
