"""Locate the pitch graze and the ring intersection."""
import FreeCAD as App
import Part

V = App.Vector
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
P = V(106.4, 22.0, -45.0)
link = Part.Shape()
link.read(OUT + "/elbow_link.brep")
arm = Part.Shape()
arm.read(OUT + "/elbow_arm.brep")
rings = Part.Shape()
rings.read(OUT + "/elbow_rings.brep")
fore = max((s for s in link.Solids if s.BoundBox.ZMin < -80), key=lambda s: s.Volume)
yoke = max(link.Solids, key=lambda s: s.Volume)
lines = []
for i, ring in enumerate(rings.Solids):
    hit = yoke.common(ring)
    if hit.Volume > 0.2:
        solids = [s for s in hit.Solids if s.Volume > 0.1]
        for solid in solids:
            com = solid.CenterOfMass
            lines.append(f"ring {i} {solid.Volume:.1f} com {com.x:.1f} {com.y:.1f} {com.z:.1f}")
moved = Part.makeCompound([fore.copy(), yoke.copy()])
moved.rotate(P, V(1, 0, 0), 15)
hit = moved.common(arm)
lines.append(f"pitch 15 {hit.Volume:.1f}")
for solid in hit.Solids:
    if solid.Volume < 0.2:
        continue
    com = solid.CenterOfMass
    box = solid.BoundBox
    lines.append(
        f"  {solid.Volume:.1f} com {com.x:.1f} {com.y:.1f} {com.z:.1f} "
        f"x {box.XMin:.1f}..{box.XMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f}"
    )
text = "\n".join(lines) + "\n"
open(OUT + "/last.txt", "w").write(text)
print(text, flush=True)
