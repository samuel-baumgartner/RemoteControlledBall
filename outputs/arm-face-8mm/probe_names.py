import FreeCAD as App
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
doc = App.openDocument(PATH)
names = sorted(o.Name for o in doc.Objects)
open("/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/names.txt", "w").write("\n".join(names) + "\n")
print("\n".join(names), flush=True)
