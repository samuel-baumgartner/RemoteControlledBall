"""Open the side-motor mouth: connector slot and gear tunnel run out to the cap."""
import os
import sys
import zipfile

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App

DST = "/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v7.FCStd"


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
d.getObject("ConnSlitR").setExpression(
    "Length",
    "Params.side_stepper_position + Params.motor_length + Params.motor_clearance + 2 mm - (Params.arm_motor_x - Params.motor_clearance)")
d.getObject("ConnSlitL").setExpression(
    ".Placement.Base.x",
    "-(Params.side_stepper_position + Params.motor_length + Params.motor_clearance + 2 mm)")
d.getObject("ConnSlitL").setExpression(
    "Length",
    "Params.side_stepper_position + Params.motor_length + Params.motor_clearance + 2 mm - Params.arm_motor_x + Params.motor_clearance")
for n in ("ConnSlitR", "ConnSlitL", "GArmDriveCut"):
    d.getObject(n).touch()
d.recompute()
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
print("invalid", bad)
motor = d.getObject("SideMotorL").Shape
frame = d.getObject("PendulumFrame").Shape
print("frame solids", len(d.getObject("PendulumFrame").Shape.Solids))
for t in (0, 10, 20, 40, 55):
    m = motor.copy()
    m.translate(App.Vector(-t, 0, 0))
    print(f"t {t} frame {m.common(frame).Volume:.0f}")
d.saveAs(DST)
inject_gui(DST, gui)
print("saved")
