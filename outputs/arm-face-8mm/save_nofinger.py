"""Install the arm with the clip finger removed. Colors and the rest of the view stay."""
import os
import re
import time

import FreeCAD as App
import FreeCADGui as Gui
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
BREP = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/arm_nofinger.brep"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
SIDE = os.path.join(OUT, "no_finger.FCStd")


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def set_world(obj, shape):
    placed = shape.copy()
    placed.Placement = obj.getGlobalPlacement().inverse() * placed.Placement
    obj.Shape = placed
    obj.purgeTouched()


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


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
    time.sleep(0.3)


def main():
    doc = App.openDocument(PATH)
    arm = Part.Shape()
    arm.read(BREP)
    if abs(arm.Volume - 9286) > 30:
        raise SystemExit(f"unexpected arm volume {arm.Volume:.0f}")
    set_world(doc.getObject("GArmR"), arm)
    set_world(doc.getObject("GArmL"), arm.mirror(V(0, 0, 0), V(1, 0, 0)))
    doc.recompute()
    shown = {}
    for obj in doc.Objects:
        try:
            shown[obj.Name] = obj.ViewObject.Visibility
        except Exception:
            pass
    window = box(88, 120, -15, 35, -20, 30)
    mark = doc.addObject("Part::Feature", "FingerMark")
    mark.Shape = world(doc.getObject("GArmR")).common(window).fuse(
        world(doc.getObject("ShellRightJ")).common(window)
    )
    doc.recompute()
    Gui.updateGui()
    view = Gui.activeDocument().activeView()
    for obj in doc.Objects:
        try:
            obj.ViewObject.Visibility = obj.Name == "FingerMark"
        except Exception:
            pass
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "finger_after.png"), 900, 700, "White")
    doc.removeObject("FingerMark")
    for obj in doc.Objects:
        if obj.Name in shown:
            try:
                obj.ViewObject.Visibility = shown[obj.Name]
            except Exception:
                pass
    if os.path.exists(SIDE):
        os.remove(SIDE)
    doc.saveAs(SIDE)
    print("saved", flush=True)
    os._exit(0)


main()
