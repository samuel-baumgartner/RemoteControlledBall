"""Offscreen pictures of the shell as it opens, then as one plain color."""
import os
import time

import FreeCAD as App
import FreeCADGui as Gui

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
os.makedirs(OUT, exist_ok=True)


def settle(view):
    Gui.updateGui()
    view.fitAll()
    Gui.updateGui()
    time.sleep(0.4)
    view.redraw()
    Gui.updateGui()


def shot(view, name):
    view.saveImage(os.path.join(OUT, name), 1400, 1000, "White")
    print("shot", name, flush=True)


def show(doc, names):
    wanted = set(names)
    for obj in doc.Objects:
        view = getattr(obj, "ViewObject", None)
        if view is None:
            continue
        view.Visibility = obj.Name in wanted


def plain(doc):
    # One material, not one color per face. That per-face list is what
    # paints the shell as a patchwork after a command-line save.
    for obj in doc.Objects:
        view = getattr(obj, "ViewObject", None)
        if view is None or not hasattr(view, "ShapeAppearance"):
            continue
        try:
            view.ShapeColor = (0.78, 0.78, 0.76)
            view.LineColor = (0.15, 0.15, 0.15)
            view.PointColor = (0.15, 0.15, 0.15)
        except Exception:
            continue


def main():
    doc = App.openDocument(PATH)
    Gui.activeDocument().activeView()
    view = Gui.activeDocument().activeView()
    view.viewAxonometric()
    show(doc, ["ShellRightJ", "ShellLeftJ"])
    settle(view)
    shot(view, "shell_as_opened.png")
    view.viewFront()
    settle(view)
    shot(view, "shell_front_as_opened.png")

    plain(doc)
    view.viewAxonometric()
    settle(view)
    shot(view, "shell_plain.png")

    show(doc, [obj.Name for obj in doc.Objects if getattr(obj, "ViewObject", None)])
    # Keep the construction shells hidden. The joined halves are the ball.
    for name in ("Shell", "ShellRight", "ShellLeft", "ShellOuter", "ShellInner", "ShellBody", "ShellAll0", "ShellHoles", "ShellAssembly", "ShellLeftBored"):
        obj = doc.getObject(name)
        if obj and obj.ViewObject:
            obj.ViewObject.Visibility = False
    view.viewAxonometric()
    settle(view)
    shot(view, "ball_plain.png")

    doc.save()
    print("saved", PATH, flush=True)
    App.closeDocument(doc.Name)


main()
