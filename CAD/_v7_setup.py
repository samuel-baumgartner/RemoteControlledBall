"""Ball v7 from v6 layout A: side steppers dropped onto a 5:1 spur mesh, coins on the weight-shift cradle.

The motor axis sits arm_axis_y forward and arm_axis_z below the axle, at the 15T/75T centre distance.
The cap, pole bearing and arm spigot stay on the v6 axle; a shaft on the driven gear feeds the existing extension.
"""
import math
import os
import re
import shutil
import sys
import time
import zipfile

# Printed parts, plus the hardware that is actually fitted. Construction solids
# (boolean inputs, keep-outs, and unused bodies) stay out of the 3D view.
PRINTED = {
    "PendulumFrame", "BatteryCase", "GArmPlateR", "WSGearPrint", "MainGear",
    "GSideExtR", "GSideExtL", "GArmR", "GArmL", "CapR", "CapL",
    "ShellRightJ", "ShellLeftJ", "GStriker",
    "GArmGearR", "GArmGearL", "GArmPinionR", "GArmPinionL",
    "GArmLidR", "GArmLidL",
}
HARDWARE = {
    "SideMotorR", "SideMotorL", "MainMotor", "WSMotor",
    "GBoard_cnc", "GBoard_steck", "GBoard_stepdown",
    "Battery", "PoleBearingR", "PoleBearingL",
    "GSwitchA", "GSwitchB", "GXT60", "GCoins",
}
KEEP_VISIBLE = PRINTED | HARDWARE | {"Pendulum", "ShellAssembly"}


def show_printed_only(path):
    """Show printed parts and fitted hardware. New features get a view provider, or FreeCAD shows them."""
    with zipfile.ZipFile(path) as zin:
        gui = zin.read("GuiDocument.xml").decode("utf-8")
        doc = zin.read("Document.xml").decode("utf-8")
        others = {n: zin.read(n) for n in zin.namelist() if n != "GuiDocument.xml"}
    template = re.search(r'(<ViewProvider name="GStriker".*?</ViewProvider>)', gui, re.S).group(1)
    have = set(re.findall(r'<ViewProvider name="([^"]+)"', gui))
    names = re.findall(r'<Object type="[^"]+" name="([^"]+)"', doc)

    def vis(block, name):
        want = "true" if name in KEEP_VISIBLE else "false"
        return re.sub(r'(<Property name="Visibility"[\s\S]*?<Bool value=")(true|false)(")',
                      rf'\g<1>{want}\3', block, count=1)

    def fix(m):
        return vis(m.group(0), m.group(1))

    gui = re.sub(r'<ViewProvider name="([^"]+)"[\s\S]*?</ViewProvider>', fix, gui)
    blocks = []
    for i, name in enumerate(n for n in names if n not in have):
        block = template.replace('name="GStriker"', f'name="{name}"', 1)
        block = re.sub(r'treeRank="\d+"', f'treeRank="{900 + i}"', block, count=1)
        blocks.append(vis(block, name))
    if blocks:
        gui = gui.replace("</ViewProviderData>", "\n        " + "\n        ".join(blocks) + "\n    </ViewProviderData>")
    count = len(re.findall(r'<ViewProvider name="', gui))
    gui = re.sub(r'(<ViewProviderData Count=")\d+(")', rf'\g<1>{count}\2', gui, count=1)
    tmp = path + ".vis_tmp"
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for n, data in others.items():
            zout.writestr(n, data, compress_type=zipfile.ZIP_DEFLATED)
        zout.writestr("GuiDocument.xml", gui, compress_type=zipfile.ZIP_DEFLATED)
    os.replace(tmp, path)

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part
import ballgen6 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
SRC, DST = ROOT + "Ball_v6.FCStd", ROOT + "Ball_v7.FCStd"
shutil.copy(SRC, DST)


def gui_blob(p):
    with zipfile.ZipFile(p) as z:
        return {n: z.read(n) for n in z.namelist() if n == "GuiDocument.xml" or n.startswith("ShapeAppearance")}


def inject_gui(p, gui):
    if not gui:
        return
    tmp = p + ".gui_tmp"
    with zipfile.ZipFile(p) as zin, zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for n in zin.namelist():
            zout.writestr(n, zin.read(n), compress_type=zipfile.ZIP_DEFLATED)
        for n, data in gui.items():
            zout.writestr(n, data, compress_type=zipfile.ZIP_DEFLATED)
    os.replace(tmp, p)


gui = gui_blob(DST)
d = App.openDocument(DST)
P = d.getObject("Params")
log = open(ROOT + "_out_v7.txt", "w")
V = App.Vector
t0 = time.time()


def add(name, typ, doc, val):
    if name not in P.PropertiesList:
        P.addProperty(typ, name, "Arm drive", doc)
    P.setExpression(name, None)
    setattr(P, name, val)


MOD = 0.8
CD = MOD * (15 + 75) / 2
AY = -8.0
AZ = -math.sqrt(CD * CD - AY * AY)
add("arm_gear_teeth", "App::PropertyInteger", "Driven gear teeth (5:1 with the pinion)", 75)
add("arm_pinion_teeth", "App::PropertyInteger", "Arm motor pinion teeth", 15)
add("arm_module", "App::PropertyLength", "Arm reduction module", MOD)
add("arm_gear_width", "App::PropertyLength", "Arm gear face width", 4.0)
add("arm_gear_gap", "App::PropertyLength", "Gap from the motor face boss to the gear", 8.5)
add("arm_motor_x", "App::PropertyDistance", "Inboard face of the right side motor", 20.5)
add("arm_axis_y", "App::PropertyDistance", "Side-motor axis y (forward of the axle)", AY)
add("arm_axis_z", "App::PropertyDistance", "Side-motor axis z, on the 5:1 centre distance", AZ)
add("arm_pinion_phase", "App::PropertyAngle", "Pinion tooth phase about its shaft", 0.0)
add("arm_shaft_end", "App::PropertyDistance", "Outboard end of the driven shaft", 97.7)
for k, v in dict(ballast_coins=0, ws_depth=33.0, ws_sun_teeth=51, ws_motor_y0=26.0, ws_switch_y=28.5, ws_gear_phase=0.0,
             swing_max=90.0, swing_max_neg=90.0).items():
    P.setExpression(k, None)
    setattr(P, k, v)
log.write(f"axis y {AY:.2f} z {AZ:.2f}  cd {CD:.2f}  sun {P.ws_sun_teeth} at depth {P.ws_depth}\n")


def ex(name, path, expr):
    d.getObject(name).setExpression(path, expr)


Y = "Params.arm_axis_y"
Z = "Params.arm_axis_z"
for side, sign in (("R", "1"), ("L", "-1")):
    body, boss, shaft, conn = (f"SideMotor{side}{p}" for p in ("Body", "Boss", "Shaft", "Conn"))
    ex(body, ".Placement.Base.y", f"{Y} - 21.15 mm")
    ex(body, ".Placement.Base.z", f"{Z} - 21.15 mm")
    ex(boss, ".Placement.Base.y", Y)
    ex(boss, ".Placement.Base.z", Z)
    ex(shaft, ".Placement.Base.y", Y)
    ex(shaft, ".Placement.Base.z", Z)
    ex(shaft, "Height", "Params.arm_gear_gap + Params.arm_gear_width + 0.3 mm")
    ex(conn, ".Placement.Base.y", f"{Y} - 8.1 mm")
    ex(conn, ".Placement.Base.z", f"{Z} - 21.15 mm - 8 mm")

ex("SideMotorRBody", ".Placement.Base.x", "Params.arm_motor_x")
ex("SideMotorRBoss", ".Placement.Base.x", "Params.arm_motor_x + Params.motor_length")
ex("SideMotorRShaft", ".Placement.Base.x", "Params.arm_motor_x + Params.motor_length")
ex("SideMotorRConn", ".Placement.Base.x", "Params.arm_motor_x")
ex("SideMotorLBody", ".Placement.Base.x", "-(Params.arm_motor_x + Params.motor_length)")
ex("SideMotorLBoss", ".Placement.Base.x", "-(Params.arm_motor_x + Params.motor_length + 2.5 mm)")
ex("SideMotorLShaft", ".Placement.Base.x",
   "-(Params.arm_motor_x + Params.motor_length + Params.arm_gear_gap + Params.arm_gear_width + 0.3 mm)")
ex("SideMotorLConn", ".Placement.Base.x", "-(Params.arm_motor_x + 9.4 mm)")

for side in ("R", "L"):
    ex(f"Pocket{side}", ".Placement.Base.y", f"{Y} - 21.15 mm - Params.motor_clearance")
    ex(f"Pocket{side}", ".Placement.Base.z", f"{Z} - 21.15 mm - Params.motor_clearance")
    ex(f"ConnSlit{side}", ".Placement.Base.y", f"{Y} - 8.1 mm - Params.motor_clearance")
    ex(f"ConnSlit{side}", ".Placement.Base.z", f"{Z} - 21.15 mm - 8 mm - Params.motor_clearance")
    ex(f"ConnSlit{side}", "Height", "10 mm")
ex("PocketR", ".Placement.Base.x", "Params.arm_motor_x - Params.motor_clearance")
ex("PocketR", "Length", "Params.side_stepper_position + Params.motor_length + Params.motor_clearance + 2 mm - (Params.arm_motor_x - Params.motor_clearance)")
ex("ConnSlitR", ".Placement.Base.x", "Params.arm_motor_x - Params.motor_clearance")
ex("ConnSlitR", "Length", "Params.side_stepper_position + Params.motor_length + Params.motor_clearance + 2 mm - (Params.arm_motor_x - Params.motor_clearance)")
ex("ConnSlitL", ".Placement.Base.x", "-(Params.side_stepper_position + Params.motor_length + Params.motor_clearance + 2 mm)")
ex("ConnSlitL", "Length", "Params.side_stepper_position + Params.motor_length + Params.motor_clearance + 2 mm - Params.arm_motor_x + Params.motor_clearance")
ex("PocketL", ".Placement.Base.x", "-(Params.side_stepper_position + Params.motor_length + Params.motor_clearance + 2 mm)")
# Side caps stay on the axle, at the holder end. The motors drop in from above; they do not use this mouth.
CAPX = "Params.side_stepper_position + Params.motor_length + Params.motor_clearance"
for side in ("R", "L"):
    ex(f"CapDisc{side}", ".Placement.Base.x",
       CAPX if side == "R" else f"-({CAPX} + Params.side_cap_thickness)")
    ex(f"CapDisc{side}", ".Placement.Base.y", "0 mm")
    ex(f"CapDisc{side}", ".Placement.Base.z", "0 mm")
# Winder was on the holder top over the motor. The hatch is there now, so the post moves outboard of it.
P.setExpression("side_winder_x", None)
P.side_winder_x = 64.0
ex("PocketL", "Length", "Params.side_stepper_position + Params.motor_length + Params.motor_clearance + 2 mm - (Params.arm_motor_x - Params.motor_clearance)")

p = bg.P(P)
gear = bg.arm_gear(p, 1)
period = 360.0 / 15


def mesh(ph):
    P.arm_pinion_phase = ph
    s = bg.arm_pinion(bg.P(P), 1)
    try:
        return s.common(gear).Volume
    except Exception:
        return 1e9


best = min((mesh(k * period / 24), k * period / 24) for k in range(24))
lo = best[1]
best = min((mesh(lo + (k - 2) * period / 96), lo + (k - 2) * period / 96) for k in range(5))
P.arm_pinion_phase = best[1]
log.write(f"pinion phase {best[1]:.3f} deg, overlap {best[0]:.4f} mm3\n")
log.flush()

for kind, name, label in (
        ("ArmGearR", "GArmGearR", "ArmGearR"), ("ArmGearL", "GArmGearL", "ArmGearL"),
        ("ArmPinionR", "GArmPinionR", "ArmPinionR"), ("ArmPinionL", "GArmPinionL", "ArmPinionL"),
        ("ArmSaddle", "GArmSaddle", "ArmSaddle"), ("ArmDriveCut", "GArmDriveCut", "ArmDriveCut"),
        ("ArmLidR", "GArmLidR", "Side motor lid right"), ("ArmLidL", "GArmLidL", "Side motor lid left")):
    if d.getObject(name) is None:
        bg.make(d, name, kind, P, label)
d.getObject("PendulumSolids").Shapes = list(d.getObject("PendulumSolids").Shapes) + [d.getObject("GArmSaddle")]
d.getObject("PendulumCutters").Shapes = list(d.getObject("PendulumCutters").Shapes) + [d.getObject("GArmDriveCut")]

P.swing = 0
for o in d.Objects:
    if hasattr(o, "Kind"):
        o.touch()
d.recompute()
log.write(f"recompute {time.time() - t0:.0f} s\n")
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
log.write(f"invalid {bad}\n")

# weight-shift tooth phase for the deeper sun
SW = bg.ws_geom(bg.P(P))
fixed = d.getObject("GArmPlateR").Shape
pin0 = d.getObject("WSGearPrint").Shape.copy()
ax_c, ax_d = V(0, 0, -SW["d"]), V(0, 1, 0)
ratio = SW["zs"] / P.ws_gear_teeth
wper = 360.0 / P.ws_gear_teeth


def pin_at(delta):
    s = pin0.copy()
    s.rotate(ax_c, ax_d, delta)
    return s


def wov(delta):
    try:
        return pin_at(delta).common(fixed).Volume
    except Exception:
        return 1e9


wbest = min((wov(k * wper / 24), k * wper / 24) for k in range(24))
lo = wbest[1]
wbest = min((wov(lo + (k - 2) * wper / 96), lo + (k - 2) * wper / 96) for k in range(5))
P.ws_gear_phase = wbest[1]
log.write(f"ws phase {wbest[1]:.3f} deg, overlap {wbest[0]:.4f} mm3 (ratio {ratio:.3f})\n")
d.recompute()
for n in ("PendulumFrame", "GArmGearR", "GArmPinionR", "GArmSaddle", "SideMotorR", "BatteryCase"):
    s = d.getObject(n).Shape
    bb = s.BoundBox
    log.write(f"{n}: {len(s.Solids)} solids {s.Volume:.0f} mm3 valid {s.isValid()} "
              f"z {bb.ZMin:.1f}..{bb.ZMax:.1f}\n")
log.write(f"time {time.time() - t0:.0f} s\n")
log.flush()
d.saveAs(DST)
inject_gui(DST, gui)
show_printed_only(DST)
log.write(f"saved, gui {len(gui)}\n")
log.close()
