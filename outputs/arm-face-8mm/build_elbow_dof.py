"""Elbow that can pitch and yaw.

The old elbow pin was buried in the clevis, so the joint could not pitch.
Two 685 ball bearings (5 x 11 x 5) carry the pitch pin in the upper arm,
and two more carry the hand on a pin at right angles. A bevel on the hand
shaft stays in mesh as the elbow pitches.
"""
import math
import traceback

import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
P = V(106.4, 22.0, -45.0)
SHIFT = V(P.x - 109.2, 0.0, P.z - (-66.0))
UY, UZ = 22.0 / 50.08, -45.0 / 50.08


def cyl(r, p0, p1):
    axis = p1 - p0
    if axis.Length < 1e-6:
        return Part.makeSphere(r, p0)
    return Part.makeCylinder(r, axis.Length, p0, axis)


def xcyl(r, x0, x1, y=P.y, z=P.z):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def ycyl(r, y0, y1, x=P.x, z=P.z):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def fuse_all(parts):
    shape = parts[0]
    for part in parts[1:]:
        shape = shape.fuse(part)
    return shape


def keep(shape, volume=2.0):
    return [s for s in shape.Solids if s.isValid() and s.Volume > volume]


def one(shape, name, lines):
    bits = keep(shape)
    lines.append(f"{name} vol {shape.Volume:.0f} solids {len(bits)}")
    if len(bits) != 1:
        for bit in bits:
            box = bit.BoundBox
            lines.append(
                f"  {bit.Volume:.0f} x {box.XMin:.0f}..{box.XMax:.0f} "
                f"y {box.YMin:.0f}..{box.YMax:.0f} z {box.ZMin:.0f}..{box.ZMax:.0f}"
            )
        raise RuntimeError(f"{name} split into {len(bits)}")
    return bits[0]


def overlap(a, b):
    if a is None or b is None or a.Volume < 1 or b.Volume < 1:
        return 0.0
    box_a, box_b = a.BoundBox, b.BoundBox
    if (
        box_a.XMax < box_b.XMin or box_a.XMin > box_b.XMax
        or box_a.YMax < box_b.YMin or box_a.YMin > box_b.YMax
        or box_a.ZMax < box_b.ZMin or box_a.ZMin > box_b.ZMax
    ):
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def spun(shape, origin, axis, deg):
    copy = shape.copy()
    copy.rotate(origin, axis, deg)
    return copy


def ring_pair(x0, length, axis):
    """685 inner and outer rings. 5 mm bore, 11 mm OD, 5 mm wide."""
    if axis == "x":
        make = lambda r, a, b: xcyl(r, a, b)
    else:
        make = lambda r, a, b: ycyl(r, a, b)
    inner = make(3.55, x0, x0 + length).cut(make(2.50, x0 - 0.2, x0 + length + 0.2))
    outer = make(5.50, x0, x0 + length).cut(make(4.45, x0 - 0.2, x0 + length + 0.2))
    return inner, outer


def bevel(apex, direction):
    outer = Part.makeCone(0.55, 4.55, 4.0, apex, direction)
    inner = Part.makeCone(0.15, 3.35, 4.3, apex - direction * 0.15, direction)
    return outer.cut(inner)


def external_tangents(p1, r1, p2, r2):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    vx, vy = dx / dist, dy / dist
    c = (r1 - r2) / dist
    h = math.sqrt(max(0.0, 1.0 - c * c))
    spans = []
    for sign in (1.0, -1.0):
        nx = vx * c - sign * h * vy
        ny = vy * c + sign * h * vx
        spans.append(((p1[0] + r1 * nx, p1[1] + r1 * ny), (p2[0] + r2 * nx, p2[1] + r2 * ny)))
    return spans


def belt(x, c1, r1, c2, r2, radius):
    parts = []
    for a, b in external_tangents(c1, r1, c2, r2):
        parts.append(cyl(radius, V(x, a[0], a[1]), V(x, b[0], b[1])))
    return parts[0].fuse(parts[1])


def main():
    lines = []
    try:
        build(lines)
    except Exception:
        lines.append(traceback.format_exc())
    text = "\n".join(lines) + "\n"
    open(OUT + "/elbow_dof.txt", "w").write(text)
    print(text, flush=True)


def build(lines):
    doc = App.openDocument(PATH)
    arm0 = world(doc.getObject("GArmR"))
    link0 = world(doc.getObject("GArmLinkR"))
    shell = world(doc.getObject("ShellRightJ"))

    fore = None
    kept = []
    for solid in link0.Solids:
        if solid.Volume < 5:
            continue
        box = solid.BoundBox
        if box.ZMin < -100:
            fore = solid
        elif 150 < solid.Volume < 300 and abs(box.Center.y) < 8 and abs(box.Center.z) < 8:
            kept.append(solid)
        elif solid.Volume < 60 and box.ZMin > -50 and box.XLength < 3:
            kept.append(solid)
    if fore is None or len(kept) != 3:
        raise RuntimeError(f"expected the forearm, the sun and two belt spans, kept {len(kept)}")
    lines.append(f"kept belt parts {len(kept)} forearm {fore.Volume:.0f}")

    # The fairing wrapped the old joint. Cut it back to a flat end.
    origin = V(106.4, 0.0, 0.0)
    direction = V(0, UY, UZ)
    tip_cut = Part.makeCylinder(36, 40, origin + direction * 44.0, direction)
    arm = arm0.cut(tip_cut)
    # Room for the pitch pulley and the drive shaft beside the joint.
    arm = arm.cut(xcyl(10.4, 103.5, 109.5))
    arm = one(arm, "arm cut", lines)

    def cheek(x0, x1):
        body = xcyl(8.2, x0, x1)
        return body.cut(xcyl(5.65, x0 - 0.3, x1 + 0.3))

    neck = Part.makeCylinder(10.0, 14.0, origin + direction * 34.0, direction)
    cheeks = fuse_all([
        cheek(88.2, 93.8),
        cheek(114.8, 120.4),
        neck,
        cyl(4.0, origin + direction * 38.0, V(91.0, P.y, P.z)),
        cyl(4.0, origin + direction * 38.0, V(117.6, P.y, P.z)),
        cyl(1.3, V(91.0, P.y, P.z + 7.8), V(91.0, P.y, P.z + 18.0)),
        cyl(2.4, V(91.0, P.y, P.z + 18.0), V(106.4, 14.0, -22.0)),
    ])
    arm = one(arm.fuse(cheeks), "arm with fork", lines)
    arm = arm.cut(xcyl(5.65, 88.0, 94.0))
    arm = arm.cut(xcyl(5.65, 114.6, 120.6))
    arm = one(arm, "arm bored", lines)

    lugs = 0.0
    for base in (0, 90, 180, 270):
        lug = Part.makeBox(3.2, 2.4, 3.25, V(98.4, -1.2, 5.65))
        lug.rotate(V(0, 0, 0), V(1, 0, 0), base)
        lugs += overlap(arm, lug)
    lines.append(f"lugs {lugs:.1f}")
    if lugs < 20:
        raise RuntimeError("shoulder lugs were cut off")

    fore = fore.copy()
    fore.translate(SHIFT)
    fore = fore.cut(Part.makeBox(50, 60, 40, V(80, -5, -53.0)))
    fore = one(fore, "bone", lines)

    pin_in = xcyl(2.50, 88.4, 94.4)
    pin_out = xcyl(2.50, 114.0, 120.2)
    collar = xcyl(4.0, 93.7, 95.6)
    hub_out = xcyl(5.4, 111.0, 114.6)
    bar_a = cyl(2.05, V(95.5, P.y, P.z + 12.0), V(116.0, P.y, P.z + 12.0))
    bar_b = cyl(2.05, V(95.5, P.y - 6.0, P.z + 10.0), V(116.0, P.y - 6.0, P.z + 10.0))
    spoke_a = cyl(1.8, V(96.3, P.y, P.z + 4.5), V(96.3, P.y, P.z + 12.0))
    spoke_b = cyl(1.8, V(96.3, P.y, P.z + 4.5), V(96.3, P.y - 6.0, P.z + 10.0))
    spoke_c = cyl(1.8, V(113.0, P.y, P.z), V(113.0, P.y, P.z + 12.0))
    spoke_d = cyl(1.8, V(113.0, P.y, P.z), V(113.0, P.y - 6.0, P.z + 10.0))
    plate_a = ycyl(8.0, 2.6, 4.6)
    plate_b = ycyl(8.0, 39.4, 41.4)
    stub_a = ycyl(2.50, 4.2, 10.8)
    stub_b = ycyl(2.50, 33.2, 39.8)
    side_a = cyl(1.7, V(106.4, 3.6, P.z + 7.4), V(106.4, P.y - 6.0, P.z + 10.0))
    side_b = cyl(1.7, V(106.4, 40.4, P.z + 7.4), V(106.4, P.y, P.z + 12.0))
    pitch_pulley = fuse_all([
        xcyl(8.0, 95.5, 97.1),
        xcyl(9.55, 95.0, 95.5),
        xcyl(9.55, 97.1, 97.6),
    ]).cut(xcyl(2.0, 94.6, 98.0))
    # The hand reaches this after about 40 degrees of inward yaw, and before the shell.
    stop = Part.makeSphere(3.2, V(84.0, P.y, -64.0))
    # Drop beside the pitch bearing, then across to the stop, so the spoke misses the ring.
    # The spoke runs beside the pitch bearing, then the stop sits on the hand's path.
    stop_spoke = fuse_all([
        cyl(1.4, V(100.0, P.y, -33.0), V(100.0, 36.0, -33.0)),
        cyl(1.4, V(100.0, 36.0, -33.0), V(84.0, 36.0, -64.0)),
        cyl(1.4, V(84.0, 36.0, -64.0), V(84.0, P.y, -64.0)),
    ])
    yoke = fuse_all([
        pin_in, pin_out, collar, hub_out, bar_a, bar_b,
        spoke_a, spoke_b, spoke_c, spoke_d, plate_a, plate_b, side_a, side_b,
        stub_a, stub_b, pitch_pulley, stop, stop_spoke,
    ])
    yoke = yoke.cut(xcyl(2.1, 98.4, 111.2))
    yoke = one(yoke, "yoke", lines)

    # Chamfer the inner top of the forearm so it can yaw past the pitch pulley.
    blocker = fuse_all([
        pitch_pulley, collar, hub_out, bar_a, bar_b,
        spoke_a, spoke_b, spoke_c, spoke_d, side_a, side_b, pin_in, pin_out,
    ])
    try:
        blocker = blocker.makeOffsetShape(0.35, 0.1)
        lines.append("blocker offset")
    except Exception as exc:
        lines.append(f"offset skipped {exc}")
    for deg in (-16, -8, 8, 16, 24, 32, 40):
        fore = fore.cut(spun(blocker, P, V(0, 1, 0), -float(deg)))
    fore = one(fore, "bone notched", lines)
    ear_a = ycyl(7.2, 5.5, 10.5)
    ear_b = ycyl(7.2, 33.5, 38.5)
    # The cross sits in the ears, outside the 5.65 bore, and the spine drops
    # into the bone on the outer side of the pitch pulley.
    cross = cyl(1.35, V(P.x, 6.2, -51.8), V(P.x, 37.8, -51.8))
    outrigger = cyl(1.6, V(P.x, P.y, -51.8), V(112.5, P.y, -58.5))
    spine = cyl(2.2, V(112.5, P.y, -58.5), V(112.5, P.y, -74.0))
    driven = bevel(P + V(0, 2.0, 0), V(0, 1, 0))
    boss = cyl(1.5, V(P.x, 26.0, -47.2), V(109.5, P.y, -51.8))
    fore = fuse_all([fore, ear_a, ear_b, cross, outrigger, spine, driven, boss])
    fore = fore.cut(ycyl(5.65, 5.2, 10.9))
    fore = fore.cut(ycyl(5.65, 33.1, 38.9))
    fore = one(fore, "forearm", lines)

    kept = [s.copy() for s in kept]
    for solid in kept:
        solid.translate(V(-10.1, 0, 0))
    hand_pulley = fuse_all([
        xcyl(4.4, 99.6, 101.0),
        xcyl(5.8, 99.2, 99.6),
        xcyl(5.8, 101.0, 101.4),
    ])
    shaft = xcyl(1.45, 99.2, 110.0)
    drive = bevel(P + V(1.8, 0, 0), V(1, 0, 0))
    drive = one(fuse_all([hand_pulley, shaft, drive]), "drive", lines)
    hand_belt = belt(100.3, (0.0, 0.0), 4.5, (P.y, P.z), 4.5, 0.50)

    rings = []
    for x0 in (88.6, 115.2):
        rings.extend(ring_pair(x0, 5.0, "x"))
    for y0 in (5.6, 33.4):
        rings.extend(ring_pair(y0, 5.0, "y"))
    ring_compound = Part.makeCompound(rings)
    # Cut each pose on its own. Fusing them first drops pieces of the swing.
    pieces = [fore, yoke, drive, hand_belt]
    for deg in (10, 20, 30, 40):
        pieces.append(spun(fore, P, V(1, 0, 0), deg))
        pieces.append(spun(yoke, P, V(1, 0, 0), deg))
    bars = fuse_all([
        cyl(2.7, V(95.5, P.y, P.z + 12.0), V(116.0, P.y, P.z + 12.0)),
        cyl(2.7, V(95.5, P.y - 6.0, P.z + 10.0), V(116.0, P.y - 6.0, P.z + 10.0)),
    ])
    for deg in (5, 15, 25, 35):
        pieces.append(spun(bars, P, V(1, 0, 0), deg))
    for deg in (-12, 15, 30, 40):
        pieces.append(spun(fore, P, V(0, 1, 0), deg))
    for index, piece in enumerate(pieces):
        try:
            nxt = arm.cut(piece)
        except Exception as exc:
            lines.append(f"cut {index} failed {exc}")
            continue
        bits = [s for s in nxt.Solids if s.isValid() and s.Volume > 1000]
        if nxt.isNull() or len(bits) != 1:
            lines.append(f"cut {index} kept the previous arm")
            continue
        arm = bits[0]
    for name, tool in (
        ("bore in", xcyl(5.75, 88.2, 94.2)),
        ("bore out", xcyl(5.75, 114.8, 120.6)),
        ("yaw bore a", ycyl(5.90, 4.8, 11.4)),
        ("yaw bore b", ycyl(5.90, 32.6, 39.4)),
    ):
        try:
            nxt = arm.cut(tool)
        except Exception as exc:
            lines.append(f"{name} failed {exc}")
            continue
        bits = [s for s in nxt.Solids if s.isValid() and s.Volume > 1000]
        if nxt.isNull() or len(bits) != 1:
            lines.append(f"{name} kept the previous arm")
            continue
        arm = bits[0]
    arm = one(arm, "arm clear", lines)
    fat_belt = belt(100.3, (0.0, 0.0), 4.5, (P.y, P.z), 4.5, 0.85)
    yoke = yoke.cut(fore).cut(drive).cut(fat_belt)
    yoke = one(yoke, "yoke clear", lines)
    arm = arm.cut(yoke).cut(drive).cut(hand_belt)
    arm = one(arm, "arm final", lines)

    # Rest clearances. Bearing faces may touch; the moving parts must not.
    pairs = {
        "fore yoke": (fore, yoke),
        "fore arm": (fore, arm),
        "fore shell": (fore, shell),
        "yoke arm": (yoke, arm),
        "yoke shell": (yoke, shell),
        "drive yoke": (drive, yoke),
        "drive fore": (drive, fore),
        "drive arm": (drive, arm),
        "belt arm": (hand_belt, arm),
        "belt yoke": (hand_belt, yoke),
    }
    for name, (a, b) in pairs.items():
        lines.append(f"rest {name} {overlap(a, b):.1f}")
    for name, solid in (("fore", fore), ("yoke", yoke), ("drive", drive), ("arm", arm)):
        lines.append(f"rest {name} rings {overlap(solid, ring_compound):.1f}")
    lines.append(f"bevel gap {fore.distToShape(drive)[0]:.2f}")

    pitching = Part.makeCompound([fore, yoke])
    lines.append("pitch")
    for deg in (-15, 0, 15, 30, 40):
        moved = spun(pitching, P, V(1, 0, 0), deg)
        fore_m = spun(fore, P, V(1, 0, 0), deg)
        lines.append(
            f"  {deg:+d} arm {overlap(moved, arm):.0f} shell {overlap(moved, shell):.0f} "
            f"drive {overlap(moved, drive):.0f} mesh {fore_m.distToShape(drive)[0]:.2f}"
        )
    lines.append("yaw")
    for deg in (-15, -8, 0, 20, 36, 44, 50, 58):
        moved = spun(fore, P, V(0, 1, 0), deg)
        lines.append(
            f"  {deg:+d} yoke {overlap(moved, yoke):.0f} arm {overlap(moved, arm):.0f} "
            f"shell {overlap(moved, shell):.0f}"
        )

    arm.exportBrep(OUT + "/elbow_arm.brep")
    link = Part.makeCompound(kept + [fore, yoke, drive, hand_belt])
    link.exportBrep(OUT + "/elbow_link.brep")
    ring_compound.exportBrep(OUT + "/elbow_rings.brep")
    lines.append("brep")


main()
