"""Take the mid-pitch skin off the arm and remeasure."""
import FreeCAD as App
import Part

V = App.Vector
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
P = V(106.4, 22.0, -45.0)
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
link = Part.Shape()
link.read(OUT + "/elbow_link.brep")
arm = Part.Shape()
arm.read(OUT + "/elbow_arm.brep")
doc = App.openDocument(PATH)
shell_obj = doc.getObject("ShellRightJ")
shell = shell_obj.Shape.copy()
shell.Placement = shell_obj.getGlobalPlacement() * shell_obj.Placement.inverse() * shell.Placement
fore = max((s for s in link.Solids if s.BoundBox.ZMin < -80), key=lambda s: s.Volume)
yoke = max(link.Solids, key=lambda s: s.Volume)
lines = [f"arm start {arm.Volume:.0f}"]
for deg in (5, 15, 25, 35):
    tool = fore.copy()
    tool.rotate(P, V(1, 0, 0), deg)
    nxt = arm.cut(tool)
    bits = [s for s in nxt.Solids if s.isValid() and s.Volume > 1000]
    if len(bits) != 1:
        lines.append(f"pitch cut {deg} solids {len(bits)}")
        continue
    arm = bits[0]
    lines.append(f"pitch cut {deg} vol {arm.Volume:.0f}")
# Shoulder lugs must still be there.
lugs = 0.0
for base in (0, 90, 180, 270):
    lug = Part.makeBox(3.2, 2.4, 3.25, V(98.4, -1.2, 5.65))
    lug.rotate(V(0, 0, 0), V(1, 0, 0), base)
    try:
        lugs += arm.common(lug).Volume
    except Exception:
        pass
lines.append(f"lugs {lugs:.1f}")


def overlap(a, b):
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


for deg in (0, 15, 30, 40):
    fore_m = fore.copy()
    yoke_m = yoke.copy()
    fore_m.rotate(P, V(1, 0, 0), deg)
    yoke_m.rotate(P, V(1, 0, 0), deg)
    moved = Part.makeCompound([fore_m, yoke_m])
    drive = min(link.Solids, key=lambda s: abs(s.Volume - 274))
    lines.append(
        f"pitch {deg:+d} arm {overlap(moved, arm):.1f} shell {overlap(moved, shell):.1f} "
        f"mesh {fore_m.distToShape(drive)[0]:.2f}"
    )
if lugs > 20 and overlap(fore, arm) < 0.5:
    arm.exportBrep(OUT + "/elbow_arm.brep")
    lines.append("arm updated")
text = "\n".join(lines) + "\n"
open(OUT + "/graze.txt", "w").write(text)
print(text, flush=True)
