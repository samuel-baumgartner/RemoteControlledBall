import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/facetypes.txt"


def shown(obj):
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    return raw.transformGeometry(obj.getGlobalPlacement().toMatrix())


doc = App.openDocument(PATH)
lines = []
for name in ("MainMotor", "WSMotor", "SideMotorR", "GArmLidR", "PendulumFrame", "BatteryCase"):
    shape = shown(doc.getObject(name))
    kinds = {}
    areas = []
    for face in shape.Faces:
        kind = type(face.Surface).__name__
        kinds[kind] = kinds.get(kind, 0) + 1
        areas.append(face.Area)
    areas.sort(reverse=True)
    lines.append(f"{name} faces {len(shape.Faces)} solids {len(shape.Solids)} {kinds} top {['%.0f' % a for a in areas[:8]]}")
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
