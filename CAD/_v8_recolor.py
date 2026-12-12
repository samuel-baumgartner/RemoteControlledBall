"""Keep the D-bore. Only nick the bit of the pinion that actually meets the shaft, and save with colors."""
import os

import FreeCAD as App
import FreeCADGui as Gui
import Part

SRC = "/tmp/v8_before.FCStd"
DST = "/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v8.FCStd"
src = App.openDocument(SRC)
dst = App.openDocument(DST)
App.setActiveDocument(dst.Name)
Gui.ActiveDocument = Gui.getDocument(dst.Name)

orig = src.getObject("WSGearPrint").Shape.copy()
motor = dst.getObject("WSMotor").Shape
hit = orig.common(motor)
b = hit.BoundBox
g = 0.35
relief = Part.makeBox(b.XLength + 2 * g, b.YLength + 2 * g, b.ZLength + 2 * g,
                      App.Vector(b.XMin - g, b.YMin - g, b.ZMin - g))
new = orig.cut(relief)
left = new.common(motor).Volume
line = (f"ws {orig.Volume:.1f} -> {new.Volume:.1f} solids {len(new.Solids)} "
        f"valid {new.isValid()} motor {left:.3f}")
if left > 0.05 or len(new.Solids) != 1 or not new.isValid():
    open("/tmp/v8_ws2.txt", "w").write("REJECT " + line + "\n")
    os._exit(1)
dst.getObject("WSGearPrint").Shape = new
dst.save()
App.closeDocument(dst.Name)
again = App.openDocument(DST)
o = again.getObject("WSGearPrint")
m = again.getObject("WSMotor").Shape
lines = [line, f"reopen motor {o.Shape.common(m).Volume:.3f} "
         f"color {tuple(round(x, 3) for x in o.ViewObject.ShapeColor[:3])} vis {o.ViewObject.Visibility}",
         f"lid {tuple(round(x, 3) for x in again.getObject('GArmLidR').ViewObject.ShapeColor[:3])}"]
open("/tmp/v8_ws2.txt", "w").write("\n".join(lines) + "\n")
os._exit(0)
