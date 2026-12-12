"""See how motor parts are placed inside the pendulum."""
import FreeCAD as App

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/motor_place.txt"
doc = App.openDocument(PATH)
lines = []
for name in ("MainMotor", "MainMotorBody", "WSMotor", "WSMotorBody", "SideMotorR", "SideMotorRBody", "BatteryCase"):
    obj = doc.getObject(name)
    if obj is None:
        lines.append(f"missing {name}")
        continue
    pl = obj.Placement
    gp = obj.getGlobalPlacement()
    box = obj.Shape.BoundBox
    parents = [p.Name for p in obj.InList]
    lines.append(
        f"{name} parents {parents} "
        f"local {pl.Base.x:.1f},{pl.Base.y:.1f},{pl.Base.z:.1f} "
        f"global {gp.Base.x:.1f},{gp.Base.y:.1f},{gp.Base.z:.1f} "
        f"shape {box.XMin:.1f}..{box.XMax:.1f} {box.YMin:.1f}..{box.YMax:.1f} {box.ZMin:.1f}..{box.ZMax:.1f}"
    )
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
