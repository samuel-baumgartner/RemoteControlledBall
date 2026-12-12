"""6802 bearings in the printed V2 seats, hollow shoulder, two belts.

The shell, caps and shields are not cut. The 15 mm journal passes the
existing 17 mm through-hole. A belt inside the shell turns the inner shaft.
A second belt runs from a pulley on that shaft to the elbow.
"""
import json
import math
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
GEOM = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/elbows-6802-nongui.FCStd"
REPORT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/elbow_faces.json"

DENS = 0.85e-6
MOTOR_KG = 0.22
Y_M = 22.0
Z_M = 3.0
Z_E = -45.0
F0 = [0.004287932313769741, -22.400881429099528, -9.368433052247847]
A = [0.0, 17.452387645065482, -13.421791320105669]
OLD_ARM_M = 0.003610235320677436
OLD_ARM_Y = 0.0
OLD_ARM_Z = -11.666043103472523

# 6802: 15 x 24 x 5. The printed pocket is x=89..94, radius 12.1.
BEARING_X0 = 89.04
BEARING_X1 = 93.96
BEARING_R = 11.98
BORE_R = 7.50
JOURNAL_R = 7.45
SHAFT_R = 1.00
SHAFT_BORE = 1.28


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def set_world(obj, shape):
    placed = shape.copy()
    placed.Placement = obj.getGlobalPlacement().inverse() * placed.Placement
    obj.Shape = placed
    obj.purgeTouched()


def com_of(shape):
    solids = shape.Solids if shape.Solids else [shape]
    vol = sum(s.Volume for s in solids)
    if vol < 1e-9:
        return V(), 0.0
    center = sum((s.CenterOfMass * s.Volume for s in solids), V()) * (1.0 / vol)
    return center, vol


def cyl(r, p0, p1):
    axis = p1 - p0
    if axis.Length < 0.05:
        raise ValueError("short cylinder")
    return Part.makeCylinder(r, axis.Length, p0, axis)


def xcyl(r, x0, x1):
    return Part.makeCylinder(r, x1 - x0, V(x0, 0, 0), V(1, 0, 0))


def tube_x(r_in, r_out, x0, x1):
    outer = xcyl(r_out, x0, x1)
    inner = xcyl(r_in, x0 - 0.2, x1 + 0.2)
    return outer.cut(inner)


def pulley(r_flange, r_core, r_hole, x0, width, y, z):
    core = Part.makeCylinder(r_core, width - 1.2, V(x0 + 0.6, y, z), V(1, 0, 0))
    flange_a = Part.makeCylinder(r_flange, 0.6, V(x0, y, z), V(1, 0, 0))
    flange_b = Part.makeCylinder(r_flange, 0.6, V(x0 + width - 0.6, y, z), V(1, 0, 0))
    shape = core.fuse(flange_a).fuse(flange_b)
    if r_hole > 0:
        shape = shape.cut(Part.makeCylinder(r_hole, width + 0.4, V(x0 - 0.2, y, z), V(1, 0, 0)))
    return shape


def mirror_x(shape):
    return shape.mirror(V(0, 0, 0), V(1, 0, 0))


def separated(a, b):
    ba, bb = a.BoundBox, b.BoundBox
    return (
        ba.XMax < bb.XMin - 0.05 or ba.XMin > bb.XMax + 0.05
        or ba.YMax < bb.YMin - 0.05 or ba.YMin > bb.YMax + 0.05
        or ba.ZMax < bb.ZMin - 0.05 or ba.ZMin > bb.ZMax + 0.05
    )


def overlap(shape, other):
    if separated(shape, other):
        return 0.0
    return shape.common(other).Volume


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


def plastic_moment(shapes):
    ey = ez = 0.0
    for shape in shapes:
        center, vol = com_of(shape)
        part = vol * DENS
        ey += part * center.y
        ez += part * center.z
    return ey, ez


def lean_of(add_y, add_z):
    fixed = [F0[0], F0[1] + add_y, F0[2] + add_z]

    def lean(deg):
        t = math.radians(deg)
        x = fixed[0] + A[0] * math.cos(t) - A[2] * math.sin(t)
        zz = fixed[2] + A[0] * math.sin(t) + A[2] * math.cos(t)
        return math.degrees(math.atan2(x, math.hypot(fixed[1] + A[1], zz)))

    vals = [lean(-90 + i * 0.5) for i in range(361)]
    return math.hypot(fixed[1] + A[1], fixed[2] + A[2]), min(vals), max(vals)


def forearm(extra):
    top = -58.0
    length = 48.0 + extra
    neck = Part.makeBox(4.2, 8.0, 6.0, V(112.4, 18.0, top))
    bar = Part.makeBox(5.0, 12.0, length, V(112.0, 16.0, top - length))
    foot = Part.makeBox(8.0, 16.0, 8.0, V(110.8, 14.0, top - length - 8.0))
    return neck.fuse(bar).fuse(foot)


def retire(obj, donor):
    obj.Shape = donor.copy()
    obj.purgeTouched()


def main():
    doc = App.openDocument(PATH)
    problems = []
    donor = doc.getObject("GArmPlateL").Shape.copy()

    shell = world(doc.getObject("ShellRightJ"))
    cap = world(doc.getObject("CapR"))
    frame = world(doc.getObject("PendulumFrame"))
    gear = world(doc.getObject("GArmGearR"))
    ext = world(doc.getObject("GSideExtR"))
    arm = world(doc.getObject("GArmR"))
    side = world(doc.getObject("SideMotorR"))
    shell_vol = shell.Volume
    shield_vols = []
    for name in ("GCncShield1", "GCncShield2"):
        shield = world(doc.getObject(name))
        shield_vols.append((name, round(shield.Volume, 1), round(shield.BoundBox.XLength, 2),
                            round(shield.BoundBox.YLength, 2), round(shield.BoundBox.ZLength, 2)))

    print("boring frame and gear for the inner shaft", flush=True)
    # The shaft pulley sits in the gap at the motor face. The frame wall
    # closes on the axle there, so the pulley gets its own round pocket.
    pulley_pocket = xcyl(7.1, 58.00, 61.05)
    frame_b = frame.cut(xcyl(SHAFT_BORE, 60.8, 66.4)).cut(pulley_pocket)
    gear_b = gear.cut(xcyl(SHAFT_BORE, 65.6, 98.4))
    print(f"frame {frame.Volume:.1f}->{frame_b.Volume:.1f} solids {len(frame_b.Solids)} valid {frame_b.isValid()}", flush=True)
    print(f"gear {gear.Volume:.1f}->{gear_b.Volume:.1f} solids {len(gear_b.Solids)} valid {gear_b.isValid()}", flush=True)
    if (not frame_b.isValid()) or len(frame_b.Solids) != 1:
        problems.append("frame bore did not stay one valid solid")
    if (not gear_b.isValid()) or len(gear_b.Solids) != 1:
        problems.append("gear bore did not stay one valid solid")

    journal = tube_x(2.70, JOURNAL_R, 88.55, 97.20)
    shoulder_in = tube_x(2.70, 8.6, 87.35, 88.98)
    shoulder_out = tube_x(2.70, 8.15, 94.02, 94.85)
    repair = tube_x(2.70, 4.85, 78.0, 88.60)
    print("fusing extension journal", flush=True)
    ext_b = ext.fuse(repair).fuse(journal).fuse(shoulder_in).fuse(shoulder_out)
    ext_b = ext_b.cut(xcyl(1.35, 97.45, 113.2))
    print(f"ext {ext.Volume:.1f}->{ext_b.Volume:.1f} solids {len(ext_b.Solids)} valid {ext_b.isValid()}", flush=True)
    if not ext_b.isValid():
        problems.append("extension is not valid")

    bearing = xcyl(BEARING_R, BEARING_X0, BEARING_X1).cut(xcyl(BORE_R, BEARING_X0 - 0.2, BEARING_X1 + 0.2))

    # Inboard belt, inside the shell, motor axis to the ball axis.
    motor = Part.makeBox(34, 42, 42, V(24, Y_M - 21, Z_M - 21))
    motor = motor.fuse(Part.makeCylinder(5, 2.5, V(56.5, Y_M, Z_M), V(1, 0, 0)))
    motor = motor.fuse(Part.makeCylinder(2.2, 2.6, V(56.6, Y_M, Z_M), V(1, 0, 0)))
    in_x, in_w = 58.30, 2.40
    motor_pulley = pulley(6.2, 3.8, 0.0, in_x, in_w, Y_M, Z_M)
    shaft_pulley = pulley(6.6, 4.2, 1.15, in_x, in_w, 0, 0)
    in_belt = belt(in_x + in_w / 2, (Y_M, Z_M), 4.15, (0.0, 0.0), 4.55, 0.42)

    # Outboard belt, one pulley on the inner shaft and one on the elbow.
    out_x, out_w = 112.70, 3.40
    sun = pulley(8.0, 5.0, 1.15, out_x, out_w, 0, 0)
    elbow_pulley = pulley(12.0, 8.0, 3.05, out_x, out_w, Y_M, Z_E)
    out_belt = belt(out_x + out_w / 2, (0.0, 0.0), 5.4, (Y_M, Z_E), 8.4, 0.55)
    inner = xcyl(SHAFT_R, in_x, out_x + out_w + 0.3)
    pin = Part.makeCylinder(2.8, 17.0, V(100.0, Y_M, Z_E), V(1, 0, 0))

    blockers = {
        "shell": shell, "cap": cap, "frame": frame_b, "gear": gear_b,
        "ext": ext_b, "arm": arm, "side": side, "bearing": bearing,
    }

    def hits(shape, names, limit):
        bad = []
        for name in names:
            vol = overlap(shape, blockers[name])
            if vol > limit:
                bad.append(f"{name} {vol:.1f}")
        return bad

    print("checking fits", flush=True)
    for label, shape, names, limit in (
        ("journal", xcyl(JOURNAL_R, 89.2, 97.05), ("shell", "bearing", "cap", "arm"), 0.5),
        ("shoulder", shoulder_in.fuse(shoulder_out), ("shell", "cap", "bearing", "arm"), 0.5),
        ("inboard belt", in_belt, ("shell", "frame", "gear", "cap", "side"), 1.0),
        ("motor pulley", motor_pulley, ("shell", "frame", "gear", "side"), 1.0),
        ("shaft pulley", shaft_pulley, ("shell", "frame", "gear"), 1.0),
        ("inner shaft", inner, ("shell", "frame", "gear", "ext", "cap", "arm", "bearing"), 1.0),
        ("outboard belt", out_belt, ("shell", "arm", "ext", "cap"), 1.0),
        ("sun", sun, ("shell", "arm", "ext"), 1.0),
        ("elbow pulley", elbow_pulley, ("shell", "arm"), 8.0),
    ):
        found = hits(shape, names, limit)
        print(f"  {label}: {found or 'clear'}", flush=True)
        if found:
            problems.append(f"{label} hits {found}")

    # The elbow pulley is allowed to meet the arm boss; a large hit means the pulley
    # landed inside the upper arm instead of outboard of it.
    elbow_arm = overlap(elbow_pulley, arm)
    print(f"elbow pulley in arm {elbow_arm:.1f}", flush=True)
    if elbow_arm > 20:
        problems.append("elbow pulley is buried in the upper arm")

    shell_hit = overlap(bearing, shell)
    print(f"bearing in shell {shell_hit:.2f}", flush=True)
    if shell_hit > 0.5:
        problems.append("6802 does not fit the printed seat")
    # Seat and through-hole, sampled on the printed shell.
    seat_air = not shell.isInside(V(91.5, 0, 11.9), 0.02, True)
    hole_air = not shell.isInside(V(95.5, 0, 7.45), 0.02, True)
    hole_wall = shell.isInside(V(95.5, 0, 8.7), 0.02, True)
    print(f"seat air {seat_air} journal air {hole_air} hole wall {hole_wall}", flush=True)
    if not (seat_air and hole_air and hole_wall):
        problems.append("printed shell seat or through-hole does not match the 6802")

    arm_center, arm_vol = com_of(arm)
    arm_mass = arm_vol * DENS
    arm_y = arm_mass * arm_center.y - OLD_ARM_M * OLD_ARM_Y
    arm_z = arm_mass * arm_center.z - OLD_ARM_M * OLD_ARM_Z
    base_y, base_z = plastic_moment([motor_pulley, shaft_pulley, in_belt, sun, out_belt, elbow_pulley, inner, pin])

    def score(extra):
        ey, ez = plastic_moment([forearm(extra)])
        add_y = 2 * MOTOR_KG * Y_M + 2 * (base_y + ey) + 2 * arm_y
        add_z = 2 * MOTOR_KG * Z_M + 2 * (base_z + ez) + 2 * arm_z
        span, lo, hi = lean_of(add_y, add_z)
        err = abs(span - 23.32) + abs(lo + 51.70) + abs(hi - 51.70)
        return span, lo, hi, err

    best = None
    for extra in range(0, 41, 2):
        span, lo, hi, err = score(extra)
        print(f"foot +{extra:4.0f}  S {span:6.2f}  lean {lo:+6.2f} {hi:+6.2f}  err {err:.2f}", flush=True)
        if best is None or err < best[0]:
            best = (err, extra, span, lo, hi)
    err, extra, span, lo, hi = best
    for extra2 in (extra - 1, extra + 1):
        if extra2 < 0:
            continue
        span2, lo2, hi2, err2 = score(extra2)
        if err2 < err:
            err, extra, span, lo, hi = err2, extra2, span2, lo2, hi2
    print(f"CHOOSE foot +{extra}  S {span:.2f}  lean {lo:+.2f}/{hi:+.2f}", flush=True)
    arm_plastic = forearm(extra)

    groups = []

    def take(name, shape, rgb):
        groups.append({"name": name, "faces": len(shape.Faces), "rgb": list(rgb)})
        return shape

    drive = Part.makeCompound([
        take("motor", motor, (230, 110, 15)),
        take("motor pulley", motor_pulley, (45, 45, 48)),
        take("inboard belt", in_belt, (20, 20, 22)),
        take("shaft pulley", shaft_pulley, (45, 45, 48)),
        take("inner shaft", inner, (190, 196, 202)),
        take("sun pulley", sun, (45, 45, 48)),
        take("elbow belt", out_belt, (20, 20, 22)),
        take("elbow pulley", elbow_pulley, (210, 40, 40)),
        take("pin", pin, (176, 184, 192)),
        take("forearm", arm_plastic, (230, 170, 30)),
    ])
    if len(drive.Faces) != sum(item["faces"] for item in groups):
        problems.append("elbow face count does not match the coloured solids")

    if problems:
        print("NOT SAVED", flush=True)
        for item in problems:
            print(" -", item, flush=True)
        return

    set_world(doc.getObject("PendulumFrame"), frame_b)
    set_world(doc.getObject("GArmGearR"), gear_b)
    set_world(doc.getObject("GArmGearL"), mirror_x(gear_b))
    set_world(doc.getObject("GSideExtR"), ext_b)
    set_world(doc.getObject("GSideExtL"), mirror_x(ext_b))
    set_world(doc.getObject("PoleBearingR"), bearing)
    set_world(doc.getObject("PoleBearingL"), mirror_x(bearing))
    set_world(doc.getObject("GElbowR"), drive)
    set_world(doc.getObject("GElbowL"), mirror_x(drive))
    for name in ("GPoleAdapterR", "GPoleAdapterL", "GOutputSpacerR", "GOutputSpacerL",
                 "BearingOuterR", "BearingOuterL", "BearingInnerR", "BearingInnerL"):
        retire(doc.getObject(name), donor)

    doc.getObject("PoleBearingR").Label = "Right 6802, 15 x 24 x 5, in the printed V2 seat"
    doc.getObject("PoleBearingL").Label = "Left 6802, 15 x 24 x 5, in the printed V2 seat"
    doc.getObject("GPoleAdapterR").Label = "Right adapter removed; the 6802 sits in the shell seat"
    doc.getObject("GPoleAdapterL").Label = "Left adapter removed; the 6802 sits in the shell seat"
    doc.getObject("GOutputSpacerR").Label = "Right 608 spacer removed; the shaft shoulders take the thrust"
    doc.getObject("GOutputSpacerL").Label = "Left 608 spacer removed; the shaft shoulders take the thrust"
    doc.getObject("GSideExtR").Label = "Right hollow shoulder, 14.9 mm journal in the 6802"
    doc.getObject("GSideExtL").Label = "Left hollow shoulder, 14.9 mm journal in the 6802"
    doc.getObject("GElbowR").Label = "Right elbow: belt to the inner shaft, belt to the elbow"
    doc.getObject("GElbowL").Label = "Left elbow: belt to the inner shaft, belt to the elbow"
    doc.getObject("GArmR").Label = "Right upper arm, on the hollow shoulder shaft"
    doc.getObject("GArmL").Label = "Left upper arm, on the hollow shoulder shaft"

    report = {
        "faces": groups,
        "foot_extra_mm": extra,
        "S": round(span, 2),
        "lean": [round(lo, 2), round(hi, 2)],
        "restore_faces": {},
        "shell_volume": round(shell_vol, 1),
        "shields": shield_vols,
    }
    with open(REPORT, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    for obj in doc.Objects:
        if hasattr(obj, "purgeTouched"):
            obj.purgeTouched()
    doc.purgeTouched()
    doc.saveAs(GEOM)
    print("SAVED", GEOM, flush=True)
    print("shell", round(shell_vol, 1), "shields", shield_vols, flush=True)


main()
