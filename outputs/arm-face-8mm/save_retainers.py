"""Install the motor retainers. Colors, the shell and the shields stay."""
import os
import re
import time
import traceback

import FreeCAD as App
import FreeCADGui as Gui
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
SIDE = os.path.join(OUT, "motor_retain.FCStd")
LOG = os.path.join(OUT, "save_retainers.txt")


def set_world(obj, shape):
    placed = shape.copy()
    placed.Placement = obj.getGlobalPlacement().inverse() * placed.Placement
    obj.Shape = placed
    obj.purgeTouched()


def frame_camera(view):
    view.setCameraType("Orthographic")
    Gui.updateGui()
    view.fitAll()
    Gui.updateGui()
    camera = view.getCamera()
    camera = re.sub(r"(?m)^(\s*nearDistance)\s+[^\n]+", r"\g<1> 0.1", camera)
    camera = re.sub(r"(?m)^(\s*farDistance)\s+[^\n]+", r"\g<1> 5000", camera)
    view.setCamera(camera)
    view.redraw()
    Gui.updateGui()
    time.sleep(0.4)


def remember(view):
    appearance = None
    try:
        appearance = view.ShapeAppearance
    except Exception:
        pass
    return {
        "color": view.ShapeColor,
        "transparency": view.Transparency,
        "appearance": appearance,
    }


def restore_look(view, saved):
    view.ShapeColor = saved["color"]
    view.Transparency = saved["transparency"]
    if saved["appearance"]:
        view.ShapeAppearance = saved["appearance"]


def install(lines):
    shapes = {}
    for name, filename, low, high in (
        ("PendulumFrame", "retain_frame.brep", 216000, 245000),
        ("BatteryCase", "retain_case.brep", 40000, 60000),
        ("GArmLidR", "retain_lid_r.brep", 10000, 20000),
        ("GArmLidL", "retain_lid_l.brep", 10000, 20000),
    ):
        shape = Part.Shape()
        shape.read(os.path.join(OUT, filename))
        if not (low < shape.Volume < high) or len(shape.Solids) != 1:
            raise RuntimeError(f"{name} {shape.Volume:.0f} solids {len(shape.Solids)}")
        shapes[name] = shape
        lines.append(f"{name} {shape.Volume:.0f}")

    doc = App.openDocument(PATH)
    if doc.getObject("GHandMassR") is not None or doc.getObject("GCncShield2") is None:
        raise RuntimeError("the file is not the two-shield model")
    for shell_name in ("ShellRightJ", "ShellLeftJ"):
        shell = doc.getObject(shell_name)
        if shell is not None and shell.ViewObject.Transparency != 80:
            shell.ViewObject.Transparency = 80

    looks = {}
    shown = {}
    for obj in doc.Objects:
        try:
            shown[obj.Name] = obj.ViewObject.Visibility
            looks[obj.Name] = remember(obj.ViewObject)
        except Exception:
            pass
    for name, shape in shapes.items():
        set_world(doc.getObject(name), shape)
    doc.recompute()
    Gui.updateGui()
    for name in shapes:
        restore_look(doc.getObject(name).ViewObject, looks[name])

    view = Gui.activeDocument().activeView()
    keep = {
        "PendulumFrame", "BatteryCase", "GArmLidR", "GArmLidL",
        "MainMotor", "WSMotor", "SideMotorR", "SideMotorL",
    }
    for obj in doc.Objects:
        try:
            obj.ViewObject.Visibility = obj.Name in keep
        except Exception:
            pass
    doc.getObject("PendulumFrame").ViewObject.Transparency = 55
    doc.getObject("BatteryCase").ViewObject.Transparency = 45
    view.viewAxonometric()
    frame_camera(view)
    view.saveImage(os.path.join(OUT, "motor_retain.png"), 1200, 900, "White")

    for obj in doc.Objects:
        if obj.Name in shown:
            try:
                obj.ViewObject.Visibility = shown[obj.Name]
            except Exception:
                pass
        if obj.Name in looks:
            try:
                restore_look(obj.ViewObject, looks[obj.Name])
            except Exception:
                pass
    for shell_name in ("ShellRightJ", "ShellLeftJ"):
        shell = doc.getObject(shell_name)
        if shell is not None:
            shell.ViewObject.Visibility = True
            shell.ViewObject.Transparency = 80
    if os.path.exists(SIDE):
        os.remove(SIDE)
    doc.saveAs(SIDE)
    lines.append(f"saved {SIDE}")


def main():
    lines = []
    try:
        install(lines)
    except Exception:
        lines.append(traceback.format_exc())
        open(LOG, "w").write("\n".join(lines) + "\n")
        print("\n".join(lines), flush=True)
        os._exit(1)
    open(LOG, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)
    os._exit(0)


main()
