"""Ball v8 from v7: side steppers slide out along the axle and the pinion runs inside a ring.

A 75-tooth internal gear at this module would put the motor body through the axle and into the main
motor, so the ring is 105 teeth and the centre distance stays 36 mm. Each stepper moves outboard
until its boss is just inboard of that ring.
"""
import math
import os
import re
import shutil
import sys
import time
import zipfile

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

    gui = re.sub(r'<ViewProvider name="([^"]+)"[\s\S]*?</ViewProvider>',
                 lambda m: vis(m.group(0), m.group(1)), gui)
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
import ballgen6 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
SRC, DST = ROOT + "Ball_v7.FCStd", ROOT + "Ball_v8.FCStd"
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
log = open(ROOT + "_out_v8.txt", "w")
t0 = time.time()


def add(name, typ, doc, val):
    if name not in P.PropertiesList:
        P.addProperty(typ, name, "Arm drive", doc)
    P.setExpression(name, None)
    setattr(P, name, val)


# 105T x 0.8 mm internal with a 15T pinion: centre distance stays 36 mm.
# Move each motor outboard by 5.4 mm so the boss stops 0.6 mm short of the ring.
add("arm_internal", "App::PropertyInteger", "1: pinion runs inside the arm ring", 1)
add("arm_gear_teeth", "App::PropertyInteger", "Internal ring teeth", 105)
add("arm_gear_width", "App::PropertyLength", "Arm gear face width", 3.2)
add("arm_gear_gap", "App::PropertyLength", "Gap from the motor face to the ring", 3.1)
add("arm_motor_x", "App::PropertyDistance", "Inboard face of the right side motor", 25.9)
for side in ("R", "L"):
    d.getObject(f"SideMotor{side}Shaft").setExpression(
        "Height", "Params.arm_gear_gap + Params.arm_gear_width")
# The left shaft is placed from its outboard end. The v7 expression kept an extra 0.3 mm past the teeth,
# which lands the tip in the ring. The right shaft is placed from the motor face and already stops at the teeth.
d.getObject("SideMotorLShaft").setExpression(
    "Placement.Base.x",
    "-(Params.arm_motor_x + Params.motor_length + Params.arm_gear_gap + Params.arm_gear_width)")

p = bg.P(P)
g = bg.arm_gear_geom(p)
log.write(f"cd {g['cd']:.2f}  axis {math.hypot(p.arm_axis_y, p.arm_axis_z):.2f}  "
          f"teeth x {g['xg0']:.2f}..{g['xg1']:.2f}  web {g['web0']:.2f}..{g['web1']:.2f}  "
          f"ro {g['ro']:.2f}\n")
log.flush()

# Tooth stations are unchanged from the search that found 8.75 deg, so the phase is reused.
P.arm_pinion_phase = 8.75
gear = bg.arm_gear(p, 1)
pin = bg.arm_pinion(bg.P(P), 1)
try:
    ov = pin.common(gear).Volume
except Exception:
    ov = -1
P.arm_pinion_phase = 10.25
try:
    bad = bg.arm_pinion(bg.P(P), 1).common(gear).Volume
except Exception:
    bad = -1
P.arm_pinion_phase = 8.75
log.write(f"pinion phase 8.750 deg, overlap {ov:.4f} mm3\n")
log.write(f"phase+1.5 overlap {bad:.2f} mm3\n")
log.flush()

P.swing = 0
for o in d.Objects:
    if hasattr(o, "Kind"):
        o.touch()
d.recompute()
log.write(f"recompute {time.time() - t0:.0f} s\n")
bad_objs = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
log.write(f"invalid {bad_objs}\n")


def vol(a, b):
    try:
        return a.common(b).Volume
    except Exception:
        return -1


pairs = [
    ("GArmGearR", "PendulumFrame"), ("GArmGearR", "CapR"), ("GArmGearR", "ShellRightJ"),
    ("GArmGearR", "GSideExtR"), ("GArmGearR", "SideMotorR"), ("GArmGearR", "MainMotor"),
    ("GArmGearR", "RingGear"), ("GArmPinionR", "GArmGearR"), ("GArmPinionR", "PendulumFrame"),
    ("SideMotorR", "PendulumFrame"), ("SideMotorR", "ShellRightJ"), ("SideMotorR", "MainMotor"),
    ("SideMotorR", "CapR"), ("GArmGearL", "PendulumFrame"), ("SideMotorL", "PendulumFrame"),
    ("SideMotorL", "ShellLeftJ"),
]
for a, b in pairs:
    log.write(f"{a} vs {b}: {vol(d.getObject(a).Shape, d.getObject(b).Shape):.1f}\n")
for n in ("GArmGearR", "GArmPinionR", "SideMotorR", "PendulumFrame"):
    s = d.getObject(n).Shape
    bb = s.BoundBox
    log.write(f"{n}: solids {len(s.Solids)} vol {s.Volume:.0f} valid {s.isValid()} "
              f"x {bb.XMin:.1f}..{bb.XMax:.1f}\n")
log.write(f"time {time.time() - t0:.0f} s\n")
log.flush()
d.saveAs(DST)
inject_gui(DST, gui)
show_printed_only(DST)
log.write("saved\n")
log.close()
print("v8 saved")
