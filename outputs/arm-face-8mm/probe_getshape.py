"""Global shapes via Part.getShape, which applies the real placement."""
import FreeCAD as App
import Part

PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/getshape.txt"
doc = App.openDocument(PATH)
frame = Part.getShape(doc.getObject("PendulumFrame"))
shell = Part.getShape(doc.getObject("ShellRightJ"))
lines = [f"frame {frame.BoundBox.XMin:.1f}..{frame.BoundBox.XMax:.1f} z {frame.BoundBox.ZMin:.1f}..{frame.BoundBox.ZMax:.1f}"]
for name in ("MainMotor", "WSMotor", "SideMotorR", "SideMotorL", "BatteryCase", "GArmLidR"):
    sh = Part.getShape(doc.getObject(name))
    b = sh.BoundBox
    # A few sample corners tell us if it sits inside the shell.
    r = max(
        (b.XMin ** 2 + b.YMin ** 2 + b.ZMin ** 2) ** 0.5,
        (b.XMax ** 2 + b.YMax ** 2 + b.ZMax ** 2) ** 0.5,
        (b.XMin ** 2 + b.YMax ** 2 + b.ZMax ** 2) ** 0.5,
    )
    lines.append(
        f"{name} x {b.XMin:.1f}..{b.XMax:.1f} y {b.YMin:.1f}..{b.YMax:.1f} "
        f"z {b.ZMin:.1f}..{b.ZMax:.1f} cornerR {r:.0f}"
    )
text = "\n".join(lines) + "\n"
open(OUT, "w").write(text)
print(text, flush=True)
