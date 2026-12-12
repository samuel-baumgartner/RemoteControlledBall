"""See how much of the clevis solid is the extra forearm, and try a short stop."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
HINGE = V(109.2, 0.0, -66.0)


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def spun(shape, deg):
    copy = shape.copy()
    copy.rotate(HINGE, V(0, 1, 0), deg)
    return copy


def overlap(a, b):
    if a is None or b is None or a.Volume < 1 or b.Volume < 1:
        return 0.0
    return a.common(b).Volume


def keep(shape):
    return [s for s in shape.Solids if s.isValid() and s.Volume > 3.0]


def main():
    doc = App.openDocument(PATH)
    link = world(doc.getObject("GArmLinkR"))
    shell = world(doc.getObject("ShellRightJ"))
    arm = world(doc.getObject("GArmR"))
    fore = clevis = None
    others = []
    for solid in link.Solids:
        if solid.Volume < 5:
            continue
        if solid.BoundBox.ZMin < -100:
            fore = solid
        elif solid.Volume > 2000 and solid.BoundBox.XMin < 50:
            clevis = solid
        else:
            others.append(solid)
    print(f"fore {fore.Volume:.0f} clevis {clevis.Volume:.0f}", flush=True)
    for limit in (95, 100, 103, 105):
        box = Part.makeBox(80, 80, 80, V(limit, -20, -120))
        kept = keep(clevis.common(box))
        vol = sum(s.Volume for s in kept)
        print(f"x>{limit} pieces {len(kept)} vol {vol:.0f}", flush=True)
    # Short stop: the forearm at 68 deg, only 12 to 26 mm from the hinge.
    band = Part.makeCylinder(26, 70, V(109.2, -5, -66), V(0, 1, 0)).cut(
        Part.makeCylinder(12, 74, V(109.2, -7, -66), V(0, 1, 0))
    )
    posed = spun(fore, 68).common(band)
    posed = posed.cut(fore).cut(spun(fore, 58)).cut(shell).cut(arm)
    bits = keep(posed)
    print(f"pad pieces {len(bits)} vol {sum(s.Volume for s in bits):.1f}", flush=True)
    if bits:
        pad = bits[0]
        for extra in bits[1:]:
            pad = pad.fuse(extra)
        box = pad.BoundBox
        print(
            f"pad {box.XLength:.1f}x{box.YLength:.1f}x{box.ZLength:.1f}"
            f"  x {box.XMin:.1f}..{box.XMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f}",
            flush=True,
        )
        print(
            f"pad vs clevis {overlap(pad, clevis):.1f}"
            f" rest {overlap(pad, fore):.1f}"
            f" at 68 {overlap(pad, spun(fore, 68)):.1f}"
            f" at 58 {overlap(pad, spun(fore, 58)):.1f}"
            f" shell {overlap(pad, shell):.1f}"
            f" arm {overlap(pad, arm):.1f}",
            flush=True,
        )


main()
