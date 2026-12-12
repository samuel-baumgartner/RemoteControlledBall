"""Plain two-hinge elbow.

Both pins are parallel to the axle, so each belt stays in one plane and
nothing has to mesh. The hinges, belts and pulleys sit outboard of the
shell and the 6802. The old shafts are cut off before those pulleys, and
the bearing housing gets a bore so the shafts are no longer buried in it.
"""
import math
import os
import traceback

import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
REPORT = os.path.join(OUT, "simple_elbow.txt")

PIN = 5.0
BORE = 5.35
PULLEY = 9.0
BELT = 1.0
CHEEK = 14.0
HUB = 7.2
SPAR = 5.0
# Hinge line. H2 continues the same ray so the fold belt and the link spar
# share one centerline and the belt can run beside the spar.
H1Y, H1Z = 24.0, -42.0
LINK = 46.0
RAY = math.hypot(H1Y, H1Z)
U_Y, U_Z = H1Y / RAY, H1Z / RAY
H2Y = H1Y + U_Y * LINK
H2Z = H1Z + U_Z * LINK
# Sideways from that ray, for the clevis bridge. Stays off both belt runs.
SIDE = (-U_Z, U_Y)
BRIDGE = 17.0
BRIDGE_R = 4.2

# Along the axle, from the shell outward. Neighbours on a pin have a
# 0.7 mm running gap. The belts start far enough out to miss the arm plate.
PLATE0, PLATE1 = 98.5, 104.5
IDLER0, IDLER1 = 107.0, 113.0
PITCH0, PITCH1 = 115.5, 121.5
CHEEK0, CHEEK1 = 124.0, 132.0
TANG0, TANG1 = 132.7, 144.3
CHEEK2, CHEEK3 = 145.0, 153.0
FLANGE0, FLANGE1 = 153.7, 156.2
PIN0, PIN1 = 97.8, 156.2
FOLD_X = 0.5 * (IDLER0 + IDLER1)
PITCH_X = 0.5 * (PITCH0 + PITCH1)
SHAFT_CUT = 105.0

FAILS = []
LINES = []


def say(line):
    LINES.append(line)
    print(line, flush=True)


def fail(line):
    FAILS.append(line)
    say("FAIL " + line)


def xcyl(radius, x0, x1, y=0.0, z=0.0):
    lo, hi = (x0, x1) if x0 <= x1 else (x1, x0)
    if hi - lo < 0.05:
        raise ValueError("cylinder shorter than 0.05")
    return Part.makeCylinder(radius, hi - lo, V(lo, y, z), V(1, 0, 0))


def xring(outer, inner, x0, x1, y=0.0, z=0.0):
    lo, hi = (x0, x1) if x0 <= x1 else (x1, x0)
    return xcyl(outer, lo, hi, y, z).cut(xcyl(inner, lo - 0.6, hi + 0.6, y, z))


def rod(radius, p0, p1):
    axis = p1 - p0
    if axis.Length < 0.05:
        raise ValueError("rod shorter than 0.05")
    return Part.makeCylinder(radius, axis.Length, p0, axis)


def slab(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def fuse_all(parts):
    shape = parts[0]
    for part in parts[1:]:
        shape = shape.fuse(part)
    return shape


def solids_of(shape, volume=1.0):
    return [item for item in shape.Solids if item.isValid() and item.Volume > volume]


def one(shape, name):
    bits = solids_of(shape)
    if len(bits) != 1:
        fail(f"{name} split into {len(bits)}")
        if not bits:
            return shape
    return max(bits, key=lambda item: item.Volume)


def overlap(a, b):
    if a is None or b is None or a.isNull() or b.isNull():
        return 0.0
    if a.Volume < 1 or b.Volume < 1:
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


def distance(a, b):
    try:
        return a.distToShape(b)[0]
    except Exception:
        return -1.0


def spun(shape, origin, deg):
    copy = shape.copy()
    copy.rotate(origin, V(1, 0, 0), deg)
    return copy


def pivot(point, origin, deg):
    vector = point - origin
    angle = math.radians(deg)
    cos, sin = math.cos(angle), math.sin(angle)
    return V(
        origin.x + vector.x,
        origin.y + vector.y * cos - vector.z * sin,
        origin.z + vector.y * sin + vector.z * cos,
    )


def strip(shape, radius):
    """Drop the pin, the bore and the pulley disks so body clearance shows."""
    tool = fuse_all([
        xcyl(radius, 90, 170, H1Y, H1Z),
        xcyl(radius, 90, 170, H2Y, H2Z),
    ])
    try:
        nxt = shape.cut(tool)
    except Exception:
        return shape
    bits = solids_of(nxt, 5)
    if not bits:
        return nxt
    return Part.makeCompound(bits)


def external_tangents(p1, r1, p2, r2):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    vx, vy = dx / dist, dy / dist
    ratio = (r1 - r2) / dist
    height = math.sqrt(max(0.0, 1.0 - ratio * ratio))
    spans = []
    for sign in (1.0, -1.0):
        nx = vx * ratio - sign * height * vy
        ny = vy * ratio + sign * height * vx
        spans.append((
            (p1[0] + r1 * nx, p1[1] + r1 * ny),
            (p2[0] + r2 * nx, p2[1] + r2 * ny),
        ))
    return spans


def belt(x, c1, r1, c2, r2):
    parts = []
    for a, b in external_tangents(c1, r1, c2, r2):
        parts.append(rod(BELT, V(x, a[0], a[1]), V(x, b[0], b[1])))
    return parts[0].fuse(parts[1])


def shown(obj):
    placed = obj.getGlobalPlacement()
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    if placed.Base.Length < 1e-7 and placed.Rotation.Angle < 1e-7:
        return raw
    try:
        return raw.transformGeometry(placed.toMatrix())
    except Exception:
        located = obj.Shape.copy()
        located.Placement = placed
        return located


def build_joint():
    """Return the arm, the moving pieces and the two axle pulleys."""
    side_y = H1Y + SIDE[0] * BRIDGE
    side_z = H1Z + SIDE[1] * BRIDGE
    side2_y = H2Y + SIDE[0] * BRIDGE
    side2_z = H2Z + SIDE[1] * BRIDGE
    h1 = V(116.0, H1Y, H1Z)
    h2 = V(116.0, H2Y, H2Z)
    direction = h2 - h1
    direction.normalize()
    outward = direction

    plate = fuse_all([
        xcyl(6.0, 98.0, PLATE1, 0, 0),
        xcyl(CHEEK, PLATE0, PLATE1, H1Y, H1Z),
        slab(PLATE0, PLATE1, -4, H1Y + 6, H1Z - 6, 6),
    ])
    plate = plate.cut(xcyl(5.0, 96, PLATE1 + 1, 0, 0))
    plate = plate.cut(xcyl(BORE, 96, PLATE1 + 1, H1Y, H1Z))
    # One bridge on the side opposite the link rail, so the slot stays open
    # and both cheeks stay attached to the plate.
    opp_y = H1Y - SIDE[0] * 18.0
    opp_z = H1Z - SIDE[1] * 18.0
    bridge = xcyl(5.0, PLATE0, CHEEK3, opp_y, opp_z)
    cheek_in = xcyl(CHEEK, CHEEK0, CHEEK1, H1Y, H1Z).cut(xcyl(BORE, CHEEK0 - 1, CHEEK1 + 1, H1Y, H1Z))
    cheek_out = xcyl(CHEEK, CHEEK2, CHEEK3, H1Y, H1Z).cut(xcyl(BORE, CHEEK2 - 1, CHEEK3 + 1, H1Y, H1Z))
    arm = one(fuse_all([plate, bridge, cheek_in, cheek_out]), "arm")

    pin = xcyl(PIN, PIN0, PIN1, H1Y, H1Z)
    hub = xcyl(HUB, TANG0, TANG1, H1Y, H1Z)
    pulley = xcyl(PULLEY, PITCH0, PITCH1, H1Y, H1Z)
    flange = xcyl(HUB, FLANGE0, FLANGE1, H1Y, H1Z)
    # Rail in the cheek slot, off to the side, so it misses the arm and the forearm hub.
    tang_x = 0.5 * (TANG0 + TANG1)
    side = V(0, SIDE[0], SIDE[1])
    rail = rod(
        4.0,
        V(tang_x, H1Y, H1Z) + side * 16,
        V(tang_x, H2Y, H2Z) + side * 16,
    )
    spoke = rod(4.0, V(tang_x, H1Y, H1Z), V(tang_x, H1Y, H1Z) + side * 16)
    cheek2_in = xcyl(CHEEK, CHEEK0, CHEEK1, H2Y, H2Z).cut(xcyl(BORE, CHEEK0 - 1, CHEEK1 + 1, H2Y, H2Z))
    cheek2_out = xcyl(CHEEK, CHEEK2, CHEEK3, H2Y, H2Z).cut(xcyl(BORE, CHEEK2 - 1, CHEEK3 + 1, H2Y, H2Z))
    bridge2 = xcyl(BRIDGE_R, CHEEK0, CHEEK3, side2_y, side2_z)
    link = one(fuse_all([pin, hub, pulley, flange, rail, spoke, cheek2_in, cheek2_out, bridge2]), "link")

    idler = one(xring(PULLEY, BORE, IDLER0, IDLER1, H1Y, H1Z), "idler")
    fore_pin = xcyl(PIN, PIN0, PIN1, H2Y, H2Z)
    fore_hub = xcyl(HUB, TANG0, TANG1, H2Y, H2Z)
    fore_pulley = xcyl(PULLEY, IDLER0, IDLER1, H2Y, H2Z)
    fore_flange = xcyl(HUB, FLANGE0, FLANGE1, H2Y, H2Z)
    tang_x = 0.5 * (TANG0 + TANG1)
    # Narrower than the cheek slot, so the bar stays 2 mm off both cheeks.
    fore_bar = rod(4.0, V(tang_x, H2Y, H2Z) + outward * 3, V(tang_x, H2Y, H2Z) + outward * 90)
    fore_knob = Part.makeSphere(8.0, V(tang_x, H2Y, H2Z) + outward * 90)
    fore = one(fuse_all([fore_pin, fore_hub, fore_pulley, fore_flange, fore_bar, fore_knob]), "fore")

    pitch_belt = belt(PITCH_X, (0.0, 0.0), PULLEY, (H1Y, H1Z), PULLEY)
    fold_in = belt(FOLD_X, (0.0, 0.0), PULLEY, (H1Y, H1Z), PULLEY)
    fold_out = belt(FOLD_X, (H1Y, H1Z), PULLEY, (H2Y, H2Z), PULLEY)
    axle_fold = one(xring(PULLEY, 3.0, IDLER0, IDLER1, 0, 0), "axle fold pulley")
    axle_pitch = one(xring(PULLEY, 3.0, PITCH0, PITCH1, 0, 0), "axle pitch pulley")
    return {
        "arm": arm,
        "link": link,
        "idler": idler,
        "fore": fore,
        "pitch_belt": pitch_belt,
        "fold_in": fold_in,
        "fold_out": fold_out,
        "axle_fold": axle_fold,
        "axle_pitch": axle_pitch,
        "h1": h1,
        "h2": h2,
    }


def require_gap(name, shape, other, limit):
    hit = overlap(shape, other)
    dist = distance(shape, other)
    say(f"  {name} hit {hit:.1f} gap {dist:.2f}")
    if hit > 0.5 or dist < limit:
        fail(f"{name} hit {hit:.1f} gap {dist:.2f}")
    return dist


def require_fit(name, shape, other):
    hit = overlap(shape, other)
    dist = distance(shape, other)
    say(f"  fit {name} hit {hit:.1f} gap {dist:.2f}")
    if hit > 0.5 or dist < 0.2 or dist > 0.9:
        fail(f"fit {name} hit {hit:.1f} gap {dist:.2f}")


def check_joint(parts):
    arm, link, fore = parts["arm"], parts["link"], parts["fore"]
    idler = parts["idler"]
    say(
        f"volumes arm {arm.Volume:.0f} link {link.Volume:.0f} "
        f"fore {fore.Volume:.0f} idler {idler.Volume:.0f}"
    )
    say(f"hinges ({H1Y:.1f},{H1Z:.1f}) and ({H2Y:.1f},{H2Z:.1f})")
    require_fit("link in arm", link, arm)
    require_fit("fore in link", fore, link)
    require_fit("idler on pin", idler, link)
    body_arm = strip(arm, 10.5)
    body_link = strip(link, 10.5)
    body_fore = strip(fore, 10.5)
    require_gap("link body", body_link, body_arm, 2.0)
    require_gap("fore body", body_fore, body_link, 2.0)
    require_gap("fore vs arm", body_fore, body_arm, 2.0)
    for name, belt_shape, skip in (
        ("pitch belt", parts["pitch_belt"], [parts["axle_pitch"], link]),
        ("fold in", parts["fold_in"], [parts["axle_fold"], idler]),
        ("fold out", parts["fold_out"], [idler, fore]),
    ):
        for label, other in (
            ("arm", arm), ("link", link), ("fore", fore), ("idler", idler),
            ("axle fold", parts["axle_fold"]), ("axle pitch", parts["axle_pitch"]),
        ):
            if any(other is item for item in skip):
                continue
            require_gap(f"{name} {label}", belt_shape, other, 2.0)
    require_gap("axle fold vs arm", parts["axle_fold"], arm, 2.0)
    require_gap("axle pitch vs arm", parts["axle_pitch"], arm, 2.0)
    require_gap("pulleys apart", parts["axle_fold"], parts["axle_pitch"], 2.0)

    h1 = parts["h1"]
    for pitch in (0, 15, 30, 40):
        moved_link = spun(link, h1, pitch)
        moved_fore = spun(fore, h1, pitch)
        moved_out = spun(parts["fold_out"], h1, pitch)
        h2 = pivot(parts["h2"], h1, pitch)
        for yaw in (-35, 0, 35):
            fore_pose = spun(moved_fore, h2, yaw)
            tag = f"pitch {pitch:+d} yaw {yaw:+d}"
            for label, a, b in (
                ("link arm", moved_link, arm),
                ("fore link", fore_pose, moved_link),
                ("fore arm", fore_pose, arm),
                ("belt arm", moved_out, arm),
            ):
                hit = overlap(a, b)
                if hit > 0.5:
                    fail(f"{tag} {label} {hit:.1f}")
            gap = distance(strip(moved_link, 11.0), body_arm)
            say(f"  {tag} body {gap:.2f}")
            if gap < 2.0:
                fail(f"{tag} body {gap:.2f}")


def trim_drive(elbow, sign):
    """Cut the shafts off at the new pulleys and hang those pulleys on them."""
    kept = []
    for solid in solids_of(elbow, 2):
        box = solid.BoundBox
        outboard = box.XMax > SHAFT_CUT if sign > 0 else box.XMin < -SHAFT_CUT
        if not outboard:
            kept.append(solid)
            continue
        if sign > 0:
            tool = slab(SHAFT_CUT, SHAFT_CUT + 80, -80, 80, -80, 80)
        else:
            tool = slab(-SHAFT_CUT - 80, -SHAFT_CUT, -80, 80, -80, 80)
        nxt = solid.cut(tool)
        bits = solids_of(nxt, 2)
        if bits:
            kept.append(max(bits, key=lambda item: item.Volume))
    lo, hi = (40.0, SHAFT_CUT) if sign > 0 else (-SHAFT_CUT, -40.0)
    inner = xcyl(2.15, lo, hi)
    ring = xcyl(4.5, lo, hi)
    shaft = max(kept, key=lambda item: overlap(item, inner))
    sleeve = max(
        (item for item in kept if item is not shaft),
        key=lambda item: overlap(item, ring) - overlap(item, inner),
    )
    say(
        f"  picked shaft {shaft.Volume:.0f} sleeve {sleeve.Volume:.0f} "
        f"core {overlap(shaft, inner):.0f} wall {overlap(sleeve, ring) - overlap(sleeve, inner):.0f}"
    )
    if overlap(shaft, inner) < 20 or overlap(sleeve, ring) - overlap(sleeve, inner) < 20:
        fail(f"drive sign {sign} shafts were not found")
        return Part.makeCompound(kept)
    others = [item for item in kept if item is not shaft and item is not sleeve]
    x_sign = 1.0 if sign > 0 else -1.0
    # The fold pulley is a ring the inner shaft passes through. The pitch
    # pulley is solid on the end of that shaft.
    fold = xring(PULLEY, 3.2, x_sign * IDLER0, x_sign * IDLER1, 0, 0)
    pitch = xcyl(PULLEY, x_sign * PITCH0, x_sign * PITCH1, 0, 0)
    shaft_neck = xcyl(1.9, x_sign * (SHAFT_CUT - 2.0), x_sign * PITCH1, 0, 0)
    sleeve_neck = xring(3.6, 2.7, x_sign * (SHAFT_CUT - 2.0), x_sign * IDLER1, 0, 0)
    say(f"  neck overlap {overlap(shaft_neck, sleeve_neck):.2f}")
    shaft = one(fuse_all([shaft, shaft_neck, pitch]), f"shaft {sign}")
    sleeve = one(fuse_all([sleeve, sleeve_neck, fold]), f"sleeve {sign}")
    say(
        f"  drive {sign:+d} shaft {shaft.Volume:.0f} sleeve {sleeve.Volume:.0f} "
        f"together {overlap(shaft, sleeve):.1f}"
    )
    if overlap(shaft, sleeve) > 1.0:
        fail(f"drive sign {sign} shaft hits the sleeve")
    return Part.makeCompound(others + [shaft, sleeve])


def bore_housing(housing, sign):
    x_sign = 1.0 if sign > 0 else -1.0
    tool = xcyl(5.0, x_sign * 86.0, x_sign * 99.0, 0, 0)
    nxt = one(housing.cut(tool), f"housing {sign}")
    return nxt


def shave_shell_kiss(shape, shell, name):
    """Ease a solid that only kisses the shell. Keep every other solid."""
    pieces = []
    for index, solid in enumerate(solids_of(shape, 2)):
        current = solid
        dist = distance(current, shell)
        if dist < 1.0 and dist >= 0:
            try:
                _dist, points, _info = current.distToShape(shell)
                radius = V(points[0][0]).Length
                current = current.common(Part.makeSphere(radius - 1.5))
            except Exception as exc:
                fail(f"{name} kiss {exc}")
            bits = solids_of(current, 2)
            if bits:
                current = max(bits, key=lambda item: item.Volume)
            dist = distance(current, shell)
            say(f"  {name} [{index}] shaved gap {dist:.2f}")
            if dist < 1.0:
                fail(f"{name} [{index}] still touches the shell")
        pieces.append(current)
    return Part.makeCompound(pieces)


def finish_drive(parts):
    doc = App.openDocument(PATH)
    shell_r = shown(doc.getObject("ShellRightJ"))
    bearing_r = shown(doc.getObject("PoleBearingR"))
    housing_r = shown(doc.getObject("HousingR"))
    elbow_r = shown(doc.getObject("GElbowR"))
    shell_l = shown(doc.getObject("ShellLeftJ"))
    bearing_l = shown(doc.getObject("PoleBearingL"))
    housing_l = shown(doc.getObject("HousingL"))
    elbow_l = shown(doc.getObject("GElbowL"))

    bored_r = bore_housing(housing_r, 1)
    bored_l = bore_housing(housing_l, -1)
    drive_r = trim_drive(elbow_r, 1)
    drive_l = trim_drive(elbow_l, -1)
    drive_r = shave_shell_kiss(drive_r, shell_r, "right drive")
    drive_l = shave_shell_kiss(drive_l, shell_l, "left drive")

    moving = Part.makeCompound([
        parts["link"], parts["fore"], parts["idler"],
        parts["pitch_belt"], parts["fold_in"], parts["fold_out"],
    ])
    for name, shape, other in (
        ("arm shell", parts["arm"], shell_r),
        ("arm bearing", parts["arm"], bearing_r),
        ("arm housing", parts["arm"], bored_r),
        ("moving shell", moving, shell_r),
        ("moving bearing", moving, bearing_r),
        ("moving housing", moving, bored_r),
        ("drive shell", drive_r, shell_r),
        ("drive bearing", drive_r, bearing_r),
        ("drive housing", drive_r, bored_r),
        ("left moving shell", moving.mirror(V(0, 0, 0), V(1, 0, 0)), shell_l),
    ):
        if name in ("arm shell", "arm housing"):
            limit = 0.4
        elif name.startswith("drive shell"):
            limit = 1.0
        else:
            limit = 2.0
        require_gap(name, shape, other, limit)
    # The mount may sit just outside the shell. The hinges may not.
    if distance(moving, shell_r) < 2.0:
        fail("moving elbow is within 2 mm of the shell")
    if FAILS:
        say("not exported")
        return

    os.makedirs(OUT, exist_ok=True)
    parts["arm"].exportBrep(os.path.join(OUT, "simple_arm.brep"))
    moving.exportBrep(os.path.join(OUT, "simple_link.brep"))
    bored_r.exportBrep(os.path.join(OUT, "simple_housing_r.brep"))
    bored_l.exportBrep(os.path.join(OUT, "simple_housing_l.brep"))
    drive_r.exportBrep(os.path.join(OUT, "simple_elbow_r.brep"))
    drive_l.exportBrep(os.path.join(OUT, "simple_elbow_l.brep"))
    say("exported")


def main():
    say(f"H2 ({H2Y:.2f},{H2Z:.2f}) link {LINK:.1f}")
    parts = build_joint()
    check_joint(parts)
    if FAILS:
        say(f"{len(FAILS)} failures before the drive edit")
        return
    say("joint clear, editing the drive")
    finish_drive(parts)
    say(f"{len(FAILS)} failures")


try:
    main()
except Exception:
    say(traceback.format_exc())
os.makedirs(OUT, exist_ok=True)
open(REPORT, "w").write("\n".join(LINES) + "\n")
