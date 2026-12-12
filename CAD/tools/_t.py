import FreeCAD as App, FreeCADGui as Gui, os
d = App.newDocument("T"); b = d.addObject("Part::Box", "B"); d.recompute()
b.ViewObject.ShapeColor = (1.0, 0.2, 0.2); b.ViewObject.Transparency = 50
d.saveAs("/home/cybersaemi/projects/RemoteControlledBall/CAD/_t.FCStd")
open("/home/cybersaemi/projects/RemoteControlledBall/CAD/_out.txt", "w").write("ok gui=" + str(App.GuiUp))
os._exit(0)
