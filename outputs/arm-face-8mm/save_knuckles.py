"""Install the printed elbow knuckles. Colors, the shell and the shields stay."""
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
SIDE = os.path.join(OUT, "elbow_knuckle.FCStd")
LOG = os.path.join(OUT, "save_knuckles.txt")


def set_world(obj, shape):
    placed = shape.copy()
    placed.Placement = obj.getGlobalPlacement().inverse() * placed.Placement
    obj.Shape = placed
    obj.purgeTouched()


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


def frame(view):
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


def drop(doc, name):
    obj = doc.getObject(name)
    if obj is None:
        return
    for parent in list(obj.InList):
        if hasattr(parent, "removeObject"):
            parent.removeObject(obj)
    doc.removeObject(name)


def install(lines):
    arm = Part.Shape()
    arm.read(os.path.join(OUT, "knuckle_arm.brep"))
    link = Part.Shape()
    link.read(os.path.join(OUT, "knuckle_link.brep"))
    if not (8000 < arm.Volume < 18000) or len(arm.Solids) != 1:
        raise RuntimeError(f"arm {arm.Volume:.0f} solids {len(arm.Solids)}")
    if not any(solid.BoundBox.ZMin < -70 for solid in link.Solids):
        raise RuntimeError("forearm missing from the link")
    lines.append(f"arm {arm.Volume:.0f} link {link.Volume:.0f} solids {len(link.Solids)}")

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

    set_world(doc.getObject("GArmR"), arm)
    set_world(doc.getObject("GArmL"), arm.mirror(V(0, 0, 0), V(1, 0, 0)))
    set_world(doc.getObject("GArmLinkR"), link)
    set_world(doc.getObject("GArmLinkL"), link.mirror(V(0, 0, 0), V(1, 0, 0)))
    for name in ("GHandClipR", "GHandClipL", "GHandGateR", "GHandGateL", "GBallRingR", "GBallRingL"):
        drop(doc, name)
    doc.getObject("GArmR").Label = "Upper arm. Printed pitch knuckles, no bearings."
    doc.getObject("GArmL").Label = "Upper arm. Printed pitch knuckles, no bearings."
    doc.getObject("GArmLinkR").Label = "Forearm and yoke. Plastic pins in plastic bores."
    doc.getObject("GArmLinkL").Label = "Forearm and yoke. Plastic pins in plastic bores."
    doc.recompute()
    Gui.updateGui()
    for name in ("GArmR", "GArmL", "GArmLinkR", "GArmLinkL"):
        if name in looks:
            restore_look(doc.getObject(name).ViewObject, looks[name])

    view = Gui.activeDocument().activeView()
    keep = {"GArmR", "GArmL", "GArmLinkR", "GArmLinkL"}
    for obj in doc.Objects:
        try:
            obj.ViewObject.Visibility = obj.Name in keep or obj.TypeId in (
                "App::Part",
                "App::DocumentObjectGroup",
            )
        except Exception:
            pass
    for name in ("ShellRightJ", "ShellLeftJ", "GBallRingR", "GBallRingL"):
        obj = doc.getObject(name)
        if obj is not None:
            try:
                obj.ViewObject.Visibility = False
            except Exception:
                pass
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "elbow_knuckle.png"), 1100, 900, "White")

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
    for name in ("GArmR", "GArmL", "GArmLinkR", "GArmLinkL"):
        obj = doc.getObject(name)
        if obj is not None:
            obj.ViewObject.Visibility = True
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
