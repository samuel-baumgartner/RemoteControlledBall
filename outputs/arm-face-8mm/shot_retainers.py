"""Picture of the pendulum with the shell hidden. Does not save the model."""
import os
import re
import time

import FreeCAD as App
import FreeCADGui as Gui

PATH = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/motor_retain.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/motor_retain.png"
KEEP = {
    "PendulumFrame", "BatteryCase", "GArmLidR", "GArmLidL",
    "MainMotor", "WSMotor", "SideMotorR", "SideMotorL",
    "GCncShield1", "GCncShield2",
}


def main():
    doc = App.openDocument(PATH)
    doc.recompute()
    Gui.updateGui()
    for obj in doc.Objects:
        view = getattr(obj, "ViewObject", None)
        if view is None:
            continue
        try:
            view.Visibility = obj.Name in KEEP or obj.TypeId in ("App::Part", "App::DocumentObjectGroup")
        except Exception:
            pass
    frame = doc.getObject("PendulumFrame")
    case = doc.getObject("BatteryCase")
    frame.ViewObject.Transparency = 62
    case.ViewObject.Transparency = 50
    view = Gui.activeDocument().activeView()
    view.viewAxonometric()
    Gui.updateGui()
    view.fitAll()
    Gui.updateGui()
    camera = view.getCamera()
    camera = re.sub(r"(?m)^(\s*nearDistance)\s+[^\n]+", r"\g<1> 0.1", camera)
    camera = re.sub(r"(?m)^(\s*farDistance)\s+[^\n]+", r"\g<1> 5000", camera)
    view.setCamera(camera)
    view.redraw()
    Gui.updateGui()
    time.sleep(0.6)
    view.saveImage(OUT, 1200, 900, "White")
    print(f"frame {frame.Shape.Volume:.0f} case {case.Shape.Volume:.0f}", flush=True)
    os._exit(0)


main()
