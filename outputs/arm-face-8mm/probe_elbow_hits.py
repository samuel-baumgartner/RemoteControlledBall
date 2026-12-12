"""Locate the remaining elbow contacts on the exported breps."""
import FreeCAD as App
import Part

V = App.Vector
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
P = V(106.4, 22.0, -45.0)


def common_box(a, b):
    try:
        hit = a.common(b)
    except Exception as exc:
        return f"err {exc}"
    if hit.Volume < 0.05:
        return "0"
    box = hit.BoundBox
    return (
        f"{hit.Volume:.1f} x {box.XMin:.1f}..{box.XMax:.1f} "
        f"y {box.YMin:.1f}..{box.YMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f}"
    )


def spun(shape, deg, axis):
    copy = shape.copy()
    copy.rotate(P, axis, deg)
    return copy


arm = Part.Shape()
arm.read(OUT + "/elbow_arm.brep")
link = Part.Shape()
link.read(OUT + "/elbow_link.brep")
rings = Part.Shape()
rings.read(OUT + "/elbow_rings.brep")
lines = []
for i, solid in enumerate(link.Solids):
    box = solid.BoundBox
    lines.append(
        f"link {i} vol {solid.Volume:.0f} x {box.XMin:.1f}..{box.XMax:.1f} "
        f"y {box.YMin:.1f}..{box.YMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f}"
    )
fore = max(link.Solids, key=lambda s: s.Volume if s.BoundBox.ZMin < -80 else -1)
yoke = max(link.Solids, key=lambda s: s.Volume)
lines.append(f"fore {fore.Volume:.0f} yoke {yoke.Volume:.0f}")
for i, ring in enumerate(rings.Solids):
    lines.append(f"ring {i} vs arm {common_box(ring, arm)}")
    lines.append(f"ring {i} vs yoke {common_box(ring, yoke)}")
    lines.append(f"ring {i} vs fore {common_box(ring, fore)}")
for deg in (40, -8):
    moved = Part.makeCompound([spun(fore, deg, V(1, 0, 0)), spun(yoke, deg, V(1, 0, 0))])
    lines.append(f"pitch {deg:+d} vs arm {common_box(moved, arm)}")
for deg in (0, 20, 35, 45, 52):
    moved = spun(fore, deg, V(0, 1, 0))
    slab = moved.common(Part.makeBox(70, 14, 16, V(70, 15, -62)))
    bits = [s for s in slab.Solids if s.Volume > 0.5]
    if bits:
        box = bits[0].BoundBox
        com = bits[0].CenterOfMass
        lines.append(
            f"fore {deg:+d} near x {box.XMin:.1f}..{box.XMax:.1f} "
            f"z {box.ZMin:.1f}..{box.ZMax:.1f} com {com.x:.1f} {com.y:.1f} {com.z:.1f}"
        )
for deg in (-20, 30, 40):
    moved = spun(fore, deg, V(0, 1, 0))
    hit = moved.common(yoke)
    lines.append(f"yaw {deg:+d} vs yoke {common_box(moved, yoke)}")
    if hit.Volume > 0.05:
        solids = [s for s in hit.Solids if s.Volume > 0.05]
        for solid in solids:
            com = solid.CenterOfMass
            box = solid.BoundBox
            lines.append(
                f"  {solid.Volume:.1f} com {com.x:.1f} {com.y:.1f} {com.z:.1f} "
                f"x {box.XMin:.1f}..{box.XMax:.1f} y {box.YMin:.1f}..{box.YMax:.1f} "
                f"z {box.ZMin:.1f}..{box.ZMax:.1f}"
            )
text = "\n".join(lines) + "\n"
open(OUT + "/elbow_hits.txt", "w").write(text)
print(text, flush=True)
