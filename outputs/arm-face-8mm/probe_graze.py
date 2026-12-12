"""Where the elbow still grazes at mid pitch."""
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
moved = Part.makeCompound([fore.copy(), yoke.copy()])
moved.rotate(P, V(1, 0, 0), 15)
hit = moved.common(arm)
lines = [f"pitch15 {hit.Volume:.2f}"]
for solid in hit.Solids:
    if solid.Volume < 0.05:
        continue
    com = solid.CenterOfMass
    box = solid.BoundBox
    lines.append(
        f"{solid.Volume:.2f} com {com.x:.1f} {com.y:.1f} {com.z:.1f} "
        f"x {box.XMin:.1f}..{box.XMax:.1f} y {box.YMin:.1f}..{box.YMax:.1f} "
        f"z {box.ZMin:.1f}..{box.ZMax:.1f}"
    )
text = "\n".join(lines) + "\n"
open(OUT + "/graze.txt", "w").write(text)
print(text, flush=True)
