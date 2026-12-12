"""Find a stop the hand reaches after 40 degrees and before the shell."""
import FreeCAD as App
import Part

V = App.Vector
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
P = V(106.4, 22.0, -45.0)
link = Part.Shape()
link.read(OUT + "/elbow_link.brep")
fore = max((s for s in link.Solids if s.BoundBox.ZMin < -80), key=lambda s: s.Volume)
lines = []
poses = {}
for deg in (0, 36, 44, 50):
    copy = fore.copy()
    copy.rotate(P, V(0, 1, 0), deg)
    poses[deg] = copy
for x in (96, 92, 88, 84, 80):
    for z in (-50, -54, -58, -64):
        ball = Part.makeSphere(3.2, V(x, 22.0, z))
        vals = []
        for deg, pose in poses.items():
            try:
                vol = pose.common(ball).Volume
            except Exception:
                vol = -1
            vals.append(f"{deg}:{vol:.0f}")
        lines.append(f"{x} {z} " + " ".join(vals))
text = "\n".join(lines) + "\n"
open(OUT + "/stop_spot.txt", "w").write(text)
print(text, flush=True)
