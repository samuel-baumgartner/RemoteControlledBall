"""Side and front pictures of the right arm after the extra forearm was cut."""
import os
import re
import time

import FreeCAD as App
import FreeCADGui as Gui

PATH = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/one_forearm.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"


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
    view.redraw()


doc = App.openDocument(PATH)
for obj in doc.Objects:
    try:
        obj.ViewObject.Visibility = obj.Name in ("GArmR", "GArmLinkR", "ShellRightJ", "ShellAssembly")
    except Exception:
        pass
view = Gui.activeDocument().activeView()
view.viewFront()
frame(view)
view.saveImage(os.path.join(OUT, "arm_front.png"), 1200, 900, "White")
view.viewRight()
frame(view)
view.saveImage(os.path.join(OUT, "arm_side.png"), 1200, 900, "White")
print("shots", flush=True)
os._exit(0)
