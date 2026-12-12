"""Show the finished ball only, in the gray already stored, and photograph it.

The command-line save had turned every construction solid on. The shell then
draws as a pile of leftover rings and cuts. Visibility comes back from the
pre-arm file. New hand parts stay shown. Nothing here changes a shape.
"""
import os
import re
import time
import zipfile

import FreeCAD as App
import FreeCADGui as Gui

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
BAK = PATH + ".bak-before-arm"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
SIDE = os.path.join(OUT, "plain.FCStd")
NEW_VISIBLE = {
    "GArmLinkR", "GArmLinkL",
    "GHandMassR", "GHandMassL",
    "GHandClipR", "GHandClipL",
    "GHandGateR", "GHandGateL",
}


def backup_visibility():
    text = zipfile.ZipFile(BAK).read("GuiDocument.xml").decode("utf-8", "replace")
    found = {}
    for part in text.split('<ViewProvider name="')[1:]:
        name = part.split('"', 1)[0]
        match = re.search(r'name="Visibility".*?<Bool value="(true|false)"', part, re.S)
        if match:
            found[name] = match.group(1) == "true"
    return found


def apply(doc, shown):
    for obj in doc.Objects:
        view = getattr(obj, "ViewObject", None)
        if view is None:
            continue
        try:
            view.Visibility = obj.Name in shown
        except Exception:
            pass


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
    time.sleep(0.5)
    view.redraw()


def shot(view, name):
    view.saveImage(os.path.join(OUT, name), 1200, 900, "White")
    print("shot", name, flush=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    old = backup_visibility()
    doc = App.openDocument(PATH)
    shown = set()
    for obj in doc.Objects:
        if obj.Name in old and old[obj.Name]:
            shown.add(obj.Name)
        elif obj.Name in NEW_VISIBLE:
            shown.add(obj.Name)
    print("shown", len(shown), sorted(shown), flush=True)
    view = Gui.activeDocument().activeView()

    apply(doc, {"ShellAssembly", "ShellRightJ", "ShellLeftJ"})
    view.viewAxonometric()
    frame(view)
    shot(view, "gui_shell_axon.png")
    view.viewFront()
    frame(view)
    shot(view, "gui_shell_front.png")
    view.viewRight()
    frame(view)
    shot(view, "gui_shell_side.png")

    apply(doc, shown)
    view.viewAxonometric()
    frame(view)
    shot(view, "gui_ball_axon.png")
    view.viewFront()
    frame(view)
    shot(view, "gui_ball_front.png")
    view.viewRight()
    frame(view)
    shot(view, "gui_ball_side.png")

    if os.path.exists(SIDE):
        os.remove(SIDE)
    doc.saveAs(SIDE)
    print("sidecar", SIDE, flush=True)
    os._exit(0)


main()
