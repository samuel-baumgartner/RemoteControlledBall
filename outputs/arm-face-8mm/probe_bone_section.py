"""See whether the forearm is one bone or two."""
import FreeCAD as App
import Part

V = App.Vector
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
link = Part.Shape()
link.read(OUT + "/elbow_link.brep")
lines = []
for solid in link.Solids:
    box = solid.BoundBox
    if box.ZMin < -70:
        lines.append(
            f"long {solid.Volume:.0f} x {box.XMin:.1f}..{box.XMax:.1f} "
            f"y {box.YMin:.1f}..{box.YMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f}"
        )
fore = max((s for s in link.Solids if s.BoundBox.ZMin < -100), key=lambda s: s.Volume)
for z0 in (-70, -85, -100):
    slab = fore.common(Part.makeBox(40, 60, 3, V(90, -10, z0)))
    bits = [s for s in slab.Solids if s.Volume > 0.5]
    lines.append(f"z {z0} pieces {len(bits)}")
    for bit in bits:
        box = bit.BoundBox
        lines.append(
            f"  {bit.Volume:.0f} x {box.XMin:.1f}..{box.XMax:.1f} "
            f"y {box.YMin:.1f}..{box.YMax:.1f}"
        )
text = "\n".join(lines) + "\n"
open(OUT + "/bone_section.txt", "w").write(text)
print(text, flush=True)
