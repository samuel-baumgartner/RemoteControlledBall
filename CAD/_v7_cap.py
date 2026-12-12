"""Move the side caps from the axle gears onto the motor mouths. Does not rebuild from v6."""
import os
import sys
import zipfile

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
DST = ROOT + "Ball_v7.FCStd"


def gui_blob(p):
    with zipfile.ZipFile(p) as z:
        return {n: z.read(n) for n in z.namelist() if n == "GuiDocument.xml" or n.startswith("ShapeAppearance")}


def inject_gui(p, gui):
    tmp = p + ".gui_tmp"
    with zipfile.ZipFile(p) as zin, zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for n in zin.namelist():
            zout.writestr(n, zin.read(n), compress_type=zipfile.ZIP_DEFLATED)
        for n, data in gui.items():
            zout.writestr(n, data, compress_type=zipfile.ZIP_DEFLATED)
    os.replace(tmp, p)


gui = gui_blob(DST)
d = App.openDocument(DST)
CAPX = "Params.side_stepper_position + Params.motor_length + Params.motor_clearance + 0.4 mm"
for side in ("R", "L"):
    disc = d.getObject(f"CapDisc{side}")
    disc.setExpression(".Placement.Base.x", CAPX if side == "R" else f"-({CAPX} + Params.side_cap_thickness)")
    disc.setExpression(".Placement.Base.y", "Params.arm_axis_y")
    disc.setExpression(".Placement.Base.z", "Params.arm_axis_z")
for n in ("GCapLugsR", "GCapLugsL", "GBayonetSlotsR", "GBayonetSlotsL", "GArmDriveCut", "CapDiscR", "CapDiscL"):
    d.getObject(n).touch()
d.recompute()
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
print("invalid", bad)
for n in ("CapL", "CapR", "GArmGearL", "SideMotorL", "PendulumFrame"):
    s = d.getObject(n).Shape
    b = s.BoundBox
    print(f"{n} solids {len(s.Solids)} [{b.XMin:.1f}..{b.XMax:.1f}, {b.YMin:.1f}..{b.YMax:.1f}, {b.ZMin:.1f}..{b.ZMax:.1f}]")
d.saveAs(DST)
inject_gui(DST, gui)
print("saved")
