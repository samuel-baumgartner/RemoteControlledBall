"""Find a visible part whose box is bigger than the ball."""
import os
import re
import zipfile

import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
BAK = PATH + ".bak-before-arm"
NEW = {
    "GArmLinkR", "GArmLinkL", "GHandMassR", "GHandMassL",
    "GHandClipR", "GHandClipL", "GHandGateR", "GHandGateL",
}


def main():
    text = zipfile.ZipFile(BAK).read("GuiDocument.xml").decode("utf-8", "replace")
    shown = set(NEW)
    for part in text.split('<ViewProvider name="')[1:]:
        name = part.split('"', 1)[0]
        match = re.search(r'name="Visibility".*?<Bool value="(true|false)"', part, re.S)
        if match and match.group(1) == "true":
            shown.add(name)
    doc = App.openDocument(PATH)
    rows = []
    for name in sorted(shown):
        obj = doc.getObject(name)
        if obj is None or not hasattr(obj, "Shape"):
            print("no shape", name, flush=True)
            continue
        box = obj.Shape.BoundBox
        if not box.isValid():
            print("invalid", name, flush=True)
            continue
        span = max(box.XLength, box.YLength, box.ZLength)
        rows.append((span, name, round(box.XMin, 1), round(box.XMax, 1), round(box.YMin, 1), round(box.YMax, 1), round(box.ZMin, 1), round(box.ZMax, 1)))
    for row in sorted(rows, reverse=True)[:25]:
        print("span", row, flush=True)


main()
