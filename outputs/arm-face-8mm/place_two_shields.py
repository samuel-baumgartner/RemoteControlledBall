"""Two CNC shields, each the v2 size, one in the tray and one stacked above it."""
import os
import re
import time

import FreeCAD as App
import FreeCADGui as Gui

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
SIDE = os.path.join(OUT, "two_shields.FCStd")
BLUE = (26 / 255, 89 / 255, 204 / 255)
GAP = 2.0


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def paint(view, rgb):
    view.ShapeColor = rgb
    try:
        view.LineColor = (0.1, 0.1, 0.1)
    except Exception:
        pass
    view.Transparency = 0
    materials = list(view.ShapeAppearance)
    if not materials:
        return
    material = materials[0]
    material.DiffuseColor = (rgb[0], rgb[1], rgb[2], 1.0)
    material.Transparency = 0.0
    view.ShapeAppearance = (material,)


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
    first = doc.getObject("GCncShield1")
    board = world(first)
    second_shape = board.copy()
    second_shape.translate(V(0, 0, board.BoundBox.ZLength + GAP))
    other = doc.getObject("GCncShield2")
    if other is not None:
        doc.removeObject("GCncShield2")
    second = doc.addObject("Part::Feature", "GCncShield2")
    second.Shape = second_shape
    first.Label = "CNC shield 1, 69 x 54 x 9.8 mm, the v2 measurement."
    second.Label = "CNC shield 2, 69 x 54 x 9.8 mm, the v2 measurement."
    doc.recompute()
    Gui.updateGui()
    paint(first.ViewObject, BLUE)
    paint(second.ViewObject, BLUE)
    second.ViewObject.Visibility = True
    box = world(second).BoundBox
    if abs(box.XLength - 69) > 0.05 or abs(box.YLength - 54) > 0.05 or abs(box.ZLength - 9.8) > 0.05:
        raise SystemExit("second shield is the wrong size")
    if abs(box.ZMin - 72.5) > 0.05:
        raise SystemExit(f"second shield z {box.ZMin:.2f} is not stacked on the first")
    view = Gui.activeDocument().activeView()
    shown = {}
    for obj in doc.Objects:
        try:
            shown[obj.Name] = obj.ViewObject.Visibility
            obj.ViewObject.Visibility = obj.Name in (
                "GCncShield1", "GCncShield2", "GBoard_steck", "GBoard_stepdown", "PendulumFrame",
            )
        except Exception:
            pass
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "two_shields.png"), 1200, 900, "White")
    for obj in doc.Objects:
        if obj.Name in shown:
            try:
                obj.ViewObject.Visibility = shown[obj.Name]
            except Exception:
                pass
    second.ViewObject.Visibility = True
    if os.path.exists(SIDE):
        os.remove(SIDE)
    doc.saveAs(SIDE)
    print("saved", flush=True)
    os._exit(0)


main()
