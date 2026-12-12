"""Put the saved part colors back, and make the shell see-through.

FreeCAD 1.1 reports every material in the pre-arm file as the same gray, so
the color has to be read from the appearance bytes and set again. The shell
keeps one color. Its old per-face list was a black patchwork.
"""
import os
import re
import struct
import time
import zipfile

import FreeCAD as App
import FreeCADGui as Gui

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
BAK = PATH + ".bak-before-arm"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
SIDE = os.path.join(OUT, "colored.FCStd")
SHELL = (204 / 255.0, 204 / 255.0, 230 / 255.0)
NEW = {
    "GHandClipR": (210 / 255.0, 90 / 255.0, 40 / 255.0),
    "GHandClipL": (210 / 255.0, 90 / 255.0, 40 / 255.0),
    "GHandGateR": (230 / 255.0, 170 / 255.0, 60 / 255.0),
    "GHandGateL": (230 / 255.0, 170 / 255.0, 60 / 255.0),
    "GHandMassR": (176 / 255.0, 184 / 255.0, 192 / 255.0),
    "GHandMassL": (176 / 255.0, 184 / 255.0, 192 / 255.0),
}


def backup_colors():
    archive = zipfile.ZipFile(BAK)
    text = archive.read("GuiDocument.xml").decode("utf-8", "replace")
    found = {}
    for part in text.split('<ViewProvider name="')[1:]:
        name = part.split('"', 1)[0]
        appearance = re.search(r'MaterialList file="([^"]+)"', part)
        transparency = re.search(r'name="Transparency".*?<Integer value="(\d+)"', part, re.S)
        if not appearance:
            continue
        data = archive.read(appearance.group(1))
        count = struct.unpack_from("<I", data)[0]
        if count <= 0:
            continue
        stride = (len(data) - 4) // count
        colors = []
        for index in range(count):
            record = data[4 + index * stride:4 + (index + 1) * stride]
            _alpha, blue, green, red = record[4:8]
            colors.append((red, green, blue))
        found[name] = (int(transparency.group(1)) if transparency else 0, colors)
    return found


def choose(colors):
    tally = {}
    for color in colors:
        if color == (0, 0, 0):
            continue
        tally[color] = tally.get(color, 0) + 1
    if not tally:
        return (180 / 255.0, 180 / 255.0, 180 / 255.0)
    red, green, blue = max(tally, key=tally.get)
    return (red / 255.0, green / 255.0, blue / 255.0)


def paint(view, rgb, transparency):
    view.ShapeColor = rgb
    try:
        view.LineColor = (0.1, 0.1, 0.1)
    except Exception:
        pass
    view.Transparency = transparency
    materials = list(view.ShapeAppearance)
    if not materials:
        return
    material = materials[0]
    material.DiffuseColor = (rgb[0], rgb[1], rgb[2], 1.0)
    material.Transparency = transparency / 100.0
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
    time.sleep(0.5)
    view.redraw()


def main():
    os.makedirs(OUT, exist_ok=True)
    saved = backup_colors()
    doc = App.openDocument(PATH)
    for name in ("Pendulum", "ShellAssembly"):
        part = doc.getObject(name)
        if part and "OverrideMaterial" in part.ViewObject.PropertiesList:
            part.ViewObject.OverrideMaterial = False
    notes = []
    for obj in doc.Objects:
        view = getattr(obj, "ViewObject", None)
        if view is None or not hasattr(view, "ShapeAppearance"):
            continue
        if obj.Name in ("ShellRightJ", "ShellLeftJ"):
            paint(view, SHELL, 80)
            notes.append(f"{obj.Name} shell 80")
            continue
        if obj.Name in NEW:
            paint(view, NEW[obj.Name], 0)
            notes.append(f"{obj.Name} new")
            continue
        if obj.Name not in saved:
            continue
        transparency, colors = saved[obj.Name]
        if obj.Name.startswith("Shell"):
            transparency = 80
        paint(view, choose(colors), transparency)
        notes.append(f"{obj.Name} {choose(colors)}")
    arm = doc.getObject("GArmR")
    for name in ("GArmLinkR", "GArmLinkL"):
        obj = doc.getObject(name)
        if obj and arm:
            paint(obj.ViewObject, tuple(arm.ViewObject.ShapeColor[:3]), 0)
            notes.append(f"{name} arm")
    open(os.path.join(OUT, "chosen_colors.txt"), "w").write("\n".join(notes) + "\n")
    view = Gui.activeDocument().activeView()
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "color_axon.png"), 1200, 900, "White")
    view.viewRight()
    frame(view)
    view.saveImage(os.path.join(OUT, "color_side.png"), 1200, 900, "White")
    if os.path.exists(SIDE):
        os.remove(SIDE)
    doc.saveAs(SIDE)
    open(os.path.join(OUT, "chosen_colors.txt"), "a").write("saved\n")
    os._exit(0)


main()
