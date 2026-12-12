"""Yaw limits with the early stop removed."""
import FreeCAD as App
import Part

V = App.Vector
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
P = V(106.4, 22.0, -45.0)
link = Part.Shape()
link.read(OUT + "/elbow_link.brep")
arm = Part.Shape()
arm.read(OUT + "/elbow_arm.brep")
fore = max((s for s in link.Solids if s.BoundBox.ZMin < -80), key=lambda s: s.Volume)
yoke = max(link.Solids, key=lambda s: s.Volume)
yoke = yoke.cut(Part.makeSphere(8.0, V(97.5, 22.0, -53.0)))
yoke = yoke.cut(Part.makeBox(20, 8, 22, V(90, 18, -56)))
lines = [f"yoke {yoke.Volume:.0f}"]


def spun(shape, deg):
    copy = shape.copy()
    copy.rotate(P, V(0, 1, 0), deg)
    return copy


for deg in (-15, 0, 20, 30, 40, 48, 55):
    moved = spun(fore, deg)
    def common(a, b):
        try:
            return a.common(b).Volume
        except Exception:
            return -1
    lines.append(
        f"{deg:+d} yoke {common(moved, yoke):.0f} arm {common(moved, arm):.0f}"
    )
text = "\n".join(lines) + "\n"
open(OUT + "/yaw_limit.txt", "w").write(text)
print(text, flush=True)
