"""Pictures of the reopened ball with the camera far enough to see the whole shell."""
import os
import re
import time

import FreeCAD as App
import FreeCADGui as Gui

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
HIDE = {
    "Shell", "ShellRight", "ShellLeft", "ShellOuter", "ShellInner",
    "ShellBody", "ShellAll0", "ShellHoles", "ShellAssembly", "ShellLeftBored",
}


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
    time.sleep(0.6)
    view.redraw()


def show(doc, names):
    wanted = set(names)
    for obj in doc.Objects:
        view = getattr(obj, "ViewObject", None)
        if view is None or obj.TypeId == "App::Part":
            continue
        try:
            view.Visibility = obj.Name in wanted
        except Exception:
            pass


def main():
    os.makedirs(OUT, exist_ok=True)
    doc = App.openDocument(PATH)
    view = Gui.activeDocument().activeView()
    show(doc, ["ShellRightJ", "ShellLeftJ"])
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "gui_shell_axon.png"), 1200, 900, "White")
    view.viewFront()
    frame(view)
    view.saveImage(os.path.join(OUT, "gui_shell_front.png"), 1200, 900, "White")

    show(doc, [obj.Name for obj in doc.Objects if obj.Name not in HIDE])
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "gui_ball_axon.png"), 1200, 900, "White")
    view.viewRight()
    frame(view)
    view.saveImage(os.path.join(OUT, "gui_ball_side.png"), 1200, 900, "White")
    print("shots done", flush=True)
    os._exit(0)


main()
