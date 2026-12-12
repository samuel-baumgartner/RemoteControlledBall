"""Print the colors FreeCAD actually exposes on the pre-arm file."""
import FreeCAD as App
import FreeCADGui as Gui

BAK = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd.bak-before-arm"
doc = App.openDocument(BAK)
Gui.ActiveDocument = Gui.getDocument(doc.Name)
lines = []
for name in ("GArmR", "Battery", "CapR", "GCncShield1", "PendulumFrame", "MainMotor", "SideMotorR", "ShellRightJ", "GElbowR", "WSMotor", "GBoard_steck"):
    obj = doc.getObject(name)
    view = obj.ViewObject
    materials = list(view.ShapeAppearance)
    colors = []
    for material in materials:
        rgb = tuple(round(c, 3) for c in material.DiffuseColor[:3])
        if rgb not in colors:
            colors.append(rgb)
    lines.append(f"{name} n {len(materials)} trans {view.Transparency} unique {colors[:6]}")
open("/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/fc_colors.txt", "w").write("\n".join(lines) + "\n")
import os
os._exit(0)
