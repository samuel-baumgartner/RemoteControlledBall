"""Put the v2 CNC shield into the ball. One board, 69 x 54 x 9.8 mm."""
import os
import re
import time

import FreeCAD as App
import FreeCADGui as Gui
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
SIDE = os.path.join(OUT, "shield.FCStd")
LEN, WID, PCB, COMP, KO = 69.0, 54.0, 1.6, 8.2, 1.3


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
    time.sleep(0.4)


def main():
    doc = App.openDocument(PATH)
    old = world(doc.getObject("GCncShield1"))
    z0 = old.BoundBox.ZMin
    y0, y1 = -32.0, 22.0
    slab = box(-LEN / 2, LEN / 2, y0, y1, z0, z0 + PCB)
    comp = box(-LEN / 2, LEN / 2, y0 + KO, y1 - KO, z0 + PCB, z0 + PCB + COMP)
    board = slab.fuse(comp)
    shield = doc.getObject("GCncShield1")
    set_world(shield, board)
    shield.Label = "CNC shield, 69 x 54 x 9.8 mm, the v2 measurement."
    other = doc.getObject("GCncShield2")
    for parent in list(other.InList):
        if hasattr(parent, "removeObject"):
            parent.removeObject(other)
    doc.removeObject("GCncShield2")
    doc.recompute()
    boxb = world(shield).BoundBox
    if abs(boxb.XLength - 69) > 0.05 or abs(boxb.YLength - 54) > 0.05 or abs(boxb.ZLength - 9.8) > 0.05:
        raise SystemExit("saved shield is the wrong size")
    view = Gui.activeDocument().activeView()
    shown = {}
    for obj in doc.Objects:
        try:
            shown[obj.Name] = obj.ViewObject.Visibility
            obj.ViewObject.Visibility = obj.Name in (
                "GCncShield1", "ShellRightJ", "ShellLeftJ", "ShellAssembly",
                "GBoard_steck", "GBoard_stepdown",
            )
        except Exception:
            pass
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "shield.png"), 1200, 900, "White")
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
