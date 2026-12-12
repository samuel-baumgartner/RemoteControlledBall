"""Clear whatever still touches the arm at 15 degrees of pitch."""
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
tool = yoke.copy()
tool.rotate(P, V(1, 0, 0), 15)
nxt = arm.cut(tool)
bits = [s for s in nxt.Solids if s.isValid() and s.Volume > 1000]
lines = [f"solids {len(bits)} vol {nxt.Volume:.0f}"]
if len(bits) == 1:
    arm = bits[0]

def overlap(a, b):
    try:
        return a.common(b).Volume
    except Exception:
        return -1

for deg in (0, 15, 30, 40):
    moved = Part.makeCompound([fore.copy(), yoke.copy()])
    moved.rotate(P, V(1, 0, 0), deg)
    lines.append(f"pitch {deg:+d} {overlap(moved, arm):.2f}")
if overlap(fore, arm) < 0.5 and overlap(yoke, arm) < 0.5:
    arm.exportBrep(OUT + "/elbow_arm.brep")
    lines.append("arm updated")
text = "\n".join(lines) + "\n"
open(OUT + "/graze.txt", "w").write(text)
print(text, flush=True)
