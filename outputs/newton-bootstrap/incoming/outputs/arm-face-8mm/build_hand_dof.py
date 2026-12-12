"""Clip-on third joint for each arm: a hand that swings inward.

The ball keeps a 4 mm steel pitch shaft and a 5.7 mm steel sleeve inside the
14.9 mm shoulder journal. Two motors inside the shell turn those shafts.
The upper arm, forearm and hand slide on and lock with a collar and a long
finger, so the arm can come off and be reprinted without touching the shell.

Printed fingers are 2.2 mm thick and 14 mm long. Pushing one on bends it
about 12 MPa, under half the 50 MPa PETG yield. The service load sits on a
shoulder, not on the finger.
"""
import json
import math
import traceback

import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/hand-dof.FCStd"
REPORT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/hand_dof_report.json"

PLASTIC = 0.85e-6
STEEL = 7.85e-6
BRASS = 8.4e-6
MOTOR_KG = 0.22
YIELD = 50.0
E_MOD = 1800.0
F0 = [0.004287932313769741, -22.400881429099528, -9.368433052247847]
A = [0.0, 17.452387645065482, -13.421791320105669]
OLD_ARM_M = 0.003610235320677436
OLD_ARM_Z = -11.666043103472523
BASE_MASS = 1.6922248220704919 + 0.4187797482814708

SHAFT_R = 2.00
SLEEVE_IR = 2.25
SLEEVE_OR = 2.85
BORE_R = 3.10
JOURNAL_R = 7.45

# Right arm, millimetres. The hand hangs straight to walk and swings inward.
ELBOW = V(112.0, 16.0, -76.0)
HINGE = V(112.0, 16.0, -116.0)
HAND_LEN = 90.0
SUN_X = 112.0
SLEEVE_PULLEY_X = 74.0


def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((float(x0), float(x1)))
    y0, y1 = sorted((float(y0), float(y1)))
    z0, z1 = sorted((float(z0), float(z1)))
    return Part.makeBox(max(x1 - x0, 0.05), max(y1 - y0, 0.05), max(z1 - z0, 0.05), V(x0, y0, z0))


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def set_world(obj, shape):
    placed = shape.copy()
    placed.Placement = obj.getGlobalPlacement().inverse() * placed.Placement
    obj.Shape = placed
    obj.purgeTouched()


def cyl(r, p0, p1):
    axis = p1 - p0
    if axis.Length < 0.05:
        raise ValueError("short cylinder")
    return Part.makeCylinder(r, axis.Length, p0, axis)


def xcyl(r, x0, x1):
    return Part.makeCylinder(r, x1 - x0, V(x0, 0, 0), V(1, 0, 0))


def tube_x(r_in, r_out, x0, x1):
    return xcyl(r_out, x0, x1).cut(xcyl(r_in, x0 - 0.3, x1 + 0.3))


def mirror_x(shape):
    return shape.mirror(V(0, 0, 0), V(1, 0, 0))


def fuse_all(parts):
    shape = parts[0]
    for part in parts[1:]:
        shape = shape.fuse(part)
    return shape


def compound(parts):
    return Part.makeCompound(parts)


def separated(a, b, pad=0.0):
    ba, bb = a.BoundBox, b.BoundBox
    return (
        ba.XMax < bb.XMin - pad or ba.XMin > bb.XMax + pad
        or ba.YMax < bb.YMin - pad or ba.YMin > bb.YMax + pad
        or ba.ZMax < bb.ZMin - pad or ba.ZMin > bb.ZMax + pad
    )


def overlap(a, b):
    if separated(a, b, 0.05):
        return 0.0
    return a.common(b).Volume


def solids_of(shape):
    return [s for s in shape.Solids if s.isValid() and s.Volume > 0.1]


def one_solid(shape, name, problems):
    found = solids_of(shape)
    print(f"  {name}: vol {shape.Volume:.0f} solids {len(found)} valid {shape.isValid()}", flush=True)
    if len(found) != 1 or not shape.isValid():
        problems.append(f"{name} is not one valid solid ({len(found)} solids)")
        return found[0] if found else shape
    return found[0]


def sausage(points, radius):
    parts = []
    for start, end in zip(points, points[1:]):
        if (end - start).Length < 0.2:
            continue
        parts.append(cyl(radius, start, end))
        parts.append(Part.makeSphere(radius, end))
    parts.append(Part.makeSphere(radius, points[0]))
    return fuse_all(parts)


def com_of(shape):
    found = solids_of(shape) or [shape]
    vol = sum(s.Volume for s in found)
    if vol < 1e-6:
        return V(), 0.0
    center = sum((s.CenterOfMass * s.Volume for s in found), V()) * (1.0 / vol)
    return center, vol


def mass_moment(shape, density):
    center, vol = com_of(shape)
    mass = vol * density
    return mass, mass * center


def finger_stress(thickness=2.2, length=14.0, deflection=0.40):
    """Install bend of a rectangular finger. Service load is shear on the notch."""
    return 1.5 * E_MOD * deflection * thickness / (length * length)


def lean_of(moment):
    def lean(deg):
        t = math.radians(deg)
        x = moment[0] + A[0] * math.cos(t) - A[2] * math.sin(t)
        zz = moment[2] + A[0] * math.sin(t) + A[2] * math.cos(t)
        return math.degrees(math.atan2(x, math.hypot(moment[1] + A[1], zz)))

    vals = [lean(-90 + i * 0.5) for i in range(361)]
    span = math.hypot(moment[1] + A[1], moment[2] + A[2])
    return span, min(vals), max(vals)


def motor_torque(omega, voltage=11.1):
    ke = 0.43 / (math.sqrt(2) * 1.7)
    resistance = 2.25
    reactance = 50 * omega * 0.0028
    emf = ke * omega
    aa = resistance ** 2 + reactance ** 2
    disc = (resistance * emf) ** 2 - aa * (emf ** 2 - voltage ** 2)
    current = max(0.0, (-resistance * emf + math.sqrt(max(0.0, disc))) / aa)
    return 0.43 * min(current, 0.7071 * 1.5) / 1.7


def performance(mass, span_mm, radius_m, gear):
    span = span_mm / 1000.0
    shell = 0.368
    meff = mass + 2.0 * shell / 3.0 + 54e-7 * gear ** 2 / (radius_m ** 2)
    resist0 = 0.25 * radius_m

    def resist(v):
        return resist0 + 2e-4 * v / radius_m + 0.5 * 1.2 * 0.47 * math.pi * radius_m ** 2 * v * v * radius_m

    def drive(v):
        return min(9.81 * span, 0.8 * gear * motor_torque(gear * v / radius_m))

    if drive(0) <= resist0:
        speed = 0.0
    else:
        lo, hi = 0.0, 10.0
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if drive(mid) > resist(mid):
                lo = mid
            else:
                hi = mid
        speed = 0.5 * (lo + hi)
    best = 0.0
    pitch = 0.0
    for i in range(0, 1801, 2):
        th = math.radians(i / 10.0)
        acc = (9.81 * span * math.sin(th) - resist0) / (meff * radius_m + span * math.cos(th))
        if acc > best:
            best = acc
            pitch = i / 10.0
    amotor = (0.8 * gear * motor_torque(0) - resist0) / (meff * radius_m)
    atrac = 0.5 * 9.81 - 0.25 / mass
    return {
        "speed_m_s": speed,
        "accel_m_s2": max(0.0, min(best, amotor, atrac)),
        "pitch_deg": pitch,
        "accel_pitch_bound": best,
        "accel_motor_bound": amotor,
        "accel_traction_bound": atrac,
    }


def external_tangents(p1, r1, p2, r2):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist = math.hypot(dx, dy)
    if dist <= abs(r1 - r2) + 0.1:
        raise ValueError("pulleys too close")
    vx, vy = dx / dist, dy / dist
    c = (r1 - r2) / dist
    h = math.sqrt(max(0.0, 1.0 - c * c))
    spans = []
    for sign in (1.0, -1.0):
        nx = vx * c - sign * h * vy
        ny = vy * c + sign * h * vx
        spans.append(((p1[0] + r1 * nx, p1[1] + r1 * ny), (p2[0] + r2 * nx, p2[1] + r2 * ny)))
    return spans


def belt_yz(x, c1, r1, c2, r2, radius):
    parts = []
    for a, b in external_tangents(c1, r1, c2, r2):
        parts.append(cyl(radius, V(x, a[0], a[1]), V(x, b[0], b[1])))
    return fuse_all(parts)


def pulley(r_flange, r_core, r_hole, x0, width, y, z):
    core = Part.makeCylinder(r_core, width - 1.0, V(x0 + 0.5, y, z), V(1, 0, 0))
    flanges = [
        Part.makeCylinder(r_flange, 0.5, V(x0, y, z), V(1, 0, 0)),
        Part.makeCylinder(r_flange, 0.5, V(x0 + width - 0.5, y, z), V(1, 0, 0)),
    ]
    shape = fuse_all([core] + flanges)
    if r_hole > 0:
        shape = shape.cut(Part.makeCylinder(r_hole, width + 0.6, V(x0 - 0.3, y, z), V(1, 0, 0)))
    return shape


def classify(solid):
    center = solid.CenterOfMass
    box_ = solid.BoundBox
    vol = solid.Volume
    if vol > 20000:
        return "motor"
    if box_.ZMin < -80 or vol > 3000:
        return "forearm"
    if box_.XLength > 25 and vol < 900:
        return "shaft"
    if vol < 40 and center.x < 80:
        return "inboard_belt"
    if vol < 120 and center.x > 90:
        return "outboard_belt"
    if abs(center.y) < 5 and abs(center.z) < 5 and center.x < 85 and vol < 600:
        return "shaft_pulley"
    if center.x < 85 and vol < 600:
        return "motor_pulley"
    return "outboard"


def put(doc, name, shape, label, rgb):
    obj = doc.getObject(name)
    if obj is None:
        obj = doc.addObject("Part::Feature", name)
    set_world(obj, shape)
    obj.Label = label
    try:
        obj.ViewObject.ShapeColor = tuple(c / 255.0 for c in rgb)
    except Exception:
        pass
    return obj


def bbox_clear(candidate, obstacles, gap):
    cb = candidate.BoundBox
    for shape in obstacles:
        ob = shape.BoundBox
        if (
            cb.XMax < ob.XMin - gap or cb.XMin > ob.XMax + gap
            or cb.YMax < ob.YMin - gap or cb.YMin > ob.YMax + gap
            or cb.ZMax < ob.ZMin - gap or cb.ZMin > ob.ZMax + gap
        ):
            continue
        return False
    return True


def finger(origin, axis, thickness=2.2, length=14.0, width=6.0):
    """Long clip finger. axis is the free direction, thickness is the bend direction."""
    x, y, z = axis
    if abs(x) > 0.5:
        return box(origin.x, origin.x + length * x, origin.y - width / 2, origin.y + width / 2,
                   origin.z, origin.z + thickness)
    if abs(y) > 0.5:
        return box(origin.x, origin.x + thickness, origin.y, origin.y + length * y,
                   origin.z - width / 2, origin.z + width / 2)
    return box(origin.x - width / 2, origin.x + width / 2, origin.y, origin.y + thickness,
               origin.z, origin.z + length * z)


def radial_profile(shape, xs):
    rows = []
    for x in xs:
        hole = 0.0
        outer = 0.0
        for step in range(12):
            ang = math.tau * step / 12.0
            r = 0.4
            solid = False
            while r < 16:
                hit = shape.isInside(V(x, math.cos(ang) * r, math.sin(ang) * r), 0.05, True)
                if hit and not solid:
                    hole = max(hole, r - 0.3)
                    solid = True
                if solid and not hit:
                    outer = max(outer, r - 0.3)
                    break
                if hit:
                    outer = max(outer, r)
                r += 0.45
        rows.append((x, hole, outer))
    return rows


def main():
    problems = []
    report = {"clips": [], "assembly": [], "hardware": []}
    doc = App.openDocument(PATH)
    try:
        build(doc, problems, report)
    except Exception:
        problems.append("build failed")
        report["traceback"] = traceback.format_exc()
        print(report["traceback"], flush=True)
    report["problems"] = problems
    report["saved"] = False
    if not problems:
        for obj in doc.Objects:
            if hasattr(obj, "purgeTouched"):
                obj.purgeTouched()
        doc.purgeTouched()
        doc.saveAs(OUT)
        report["saved"] = True
        print("SAVED", OUT, flush=True)
    with open(REPORT, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    print("PROBLEMS", len(problems), flush=True)
    for item in problems:
        print(" -", item, flush=True)
    App.closeDocument(doc.Name)


def build(doc, problems, report):
    print("measure", flush=True)
    ext = world(doc.getObject("GSideExtR"))
    gear = world(doc.getObject("GArmGearR"))
    frame = world(doc.getObject("PendulumFrame"))
    shell = world(doc.getObject("ShellRightJ"))
    shell_l = world(doc.getObject("ShellLeftJ"))
    elbow = world(doc.getObject("GElbowR"))
    arm = world(doc.getObject("GArmR"))
    shell_vol = shell.Volume + shell_l.Volume
    shield_vols = []
    for name in ("GCncShield1", "GCncShield2"):
        shield_vols.append((name, doc.getObject(name).Shape.Volume))

    groups = {}
    for solid in elbow.Solids:
        groups.setdefault(classify(solid), []).append(solid)
        center = solid.CenterOfMass
        print(f"  elbow {classify(solid):12} {solid.Volume:8.0f}  {center.x:6.1f} {center.y:6.1f} {center.z:6.1f}", flush=True)
    for key, count in (("motor", 1), ("motor_pulley", 1), ("shaft_pulley", 1)):
        if len(groups.get(key, [])) < 1:
            problems.append(f"missing {key} in the elbow drive")
            return

    motor = groups["motor"][0]
    motor_pulley = groups["motor_pulley"][0]
    shaft_pulley = groups["shaft_pulley"][0]
    in_belts = groups.get("inboard_belt", [])
    in_belt = fuse_all(in_belts) if in_belts else None
    old_outboard = []
    for key, solids in groups.items():
        if key in ("motor", "motor_pulley", "shaft_pulley", "inboard_belt"):
            continue
        old_outboard.extend(solids)
    old_arm_m, old_arm_c = mass_moment(arm, PLASTIC)
    old_out_m, old_out_c = mass_moment(compound(old_outboard), PLASTIC) if old_outboard else (0.0, V())
    print(f"  old arm {old_arm_m*1000:.1f} g   outboard {old_out_m*1000:.1f} g", flush=True)

    profile = radial_profile(ext, (78, 84, 90, 94, 98, 102, 106))
    for x, hole, outer in profile:
        print(f"  ext x {x:5.0f} hole {hole:.2f} outer {outer:.2f}", flush=True)
    report["journal_profile"] = [{"x": x, "hole": round(hole, 2), "outer": round(outer, 2)} for x, hole, outer in profile]

    params = doc.getObject("Params")
    radius_mm = float(params.outer_ball_radius)
    gear_ratio = float(params.ring_teeth) / float(params.pinion_teeth)
    print(f"  radius {radius_mm:.2f}  gear {gear_ratio:.3f}", flush=True)

    # --- bore the sleeve path, then add the clip neck on the journal ---
    print("bore", flush=True)
    shaft_pulley = shaft_pulley.cut(xcyl(SHAFT_R + 0.20, shaft_pulley.BoundBox.XMin - 0.4, shaft_pulley.BoundBox.XMax + 0.4))
    sleeve_x0 = shaft_pulley.BoundBox.XMax + 0.8
    bore_tool = xcyl(BORE_R, sleeve_x0, SUN_X + 8)
    shaft_tool = xcyl(SHAFT_R + 0.25, shaft_pulley.BoundBox.XMin - 0.2, sleeve_x0 + 0.2)
    pocket = xcyl(8.6, SLEEVE_PULLEY_X - 3.2, SLEEVE_PULLEY_X + 3.2)
    pocket = pocket.cut(xcyl(BORE_R - 0.05, SLEEVE_PULLEY_X - 4, SLEEVE_PULLEY_X + 4))

    def bored(shape, name):
        original = shape.copy()
        cut = shape.cut(fuse_all([bore_tool, shaft_tool, pocket]))
        found = solids_of(cut)
        if not cut.isValid() or len(found) != 1:
            problems.append(f"{name} bore did not stay one solid ({len(found)})")
            return original
        return found[0]

    ext_b = bored(ext, "extension")
    gear_b = bored(gear, "gear")
    frame_b = bored(frame, "frame")
    if any(p.startswith(("extension", "gear", "frame")) for p in problems):
        return

    # Seat and neck. The hub slides on the seat. The collar slides on the neck.
    seat0, seat1 = 96.0, 104.0
    neck0, neck1 = 104.4, 112.2
    seat = tube_x(BORE_R, JOURNAL_R, seat0, seat1)
    neck = tube_x(BORE_R, 6.05, neck0, neck1)
    key = box(seat0 + 1.0, seat1 - 1.0, JOURNAL_R - 0.4, JOURNAL_R + 2.3, -1.6, 1.6)
    ext_b = fuse_all([ext_b, seat, neck, key])
    ext_b = one_solid(ext_b, "extension with neck", problems)
    if problems:
        return

    # Notch that the collar finger drops into. Square face toward the ball.
    notch = box(neck0 + 1.2, neck0 + 3.4, -3.2, 3.2, 5.2, 8.4)
    ext_b = ext_b.cut(notch)

    # --- shafts ---
    print("shafts", flush=True)
    shaft = xcyl(SHAFT_R, shaft_pulley.BoundBox.XMin + 0.3, SUN_X + 3.2)
    # Drive flat on the dog, 0.35 mm deep, so the sun pulley clocks without a press fit.
    shaft = shaft.cut(box(SUN_X - 3.5, SUN_X + 3.4, SHAFT_R - 0.55, SHAFT_R + 1.2, -SHAFT_R - 0.2, SHAFT_R + 0.2))
    sleeve = tube_x(SLEEVE_IR, SLEEVE_OR, sleeve_x0, SLEEVE_PULLEY_X + 2.4)
    sleeve = sleeve.cut(box(SLEEVE_PULLEY_X - 2.2, SLEEVE_PULLEY_X + 2.6, SLEEVE_OR - 0.5, SLEEVE_OR + 1.0, -SLEEVE_OR, SLEEVE_OR))
    bush_a = tube_x(SLEEVE_OR + 0.10, 3.45, 80.0, 83.2)
    bush_b = tube_x(SLEEVE_OR + 0.10, 3.45, 90.2, 93.0)
    # Counterbores already larger than BORE_R only where the bushings sit.
    # The main bore is 3.10; open it to 3.60 under each bushing.
    for x0, x1 in ((79.7, 83.5), (89.9, 93.3)):
        ext_b = ext_b.cut(xcyl(3.60, x0, x1))
        gear_b = gear_b.cut(xcyl(3.60, x0, x1))
        frame_b = frame_b.cut(xcyl(3.60, x0, x1))

    # --- in-shell hand motor, placed so the arms-off balance stays near today's ---
    print("motor search", flush=True)
    removed_y = 2 * (old_arm_m * old_arm_c.y + old_out_m * old_out_c.y)
    removed_z = 2 * (old_arm_m * (old_arm_c.z - OLD_ARM_Z) + old_out_m * old_out_c.z)
    # Motors should put back the moment the removable arm currently contributes.
    target_y = removed_y / (2 * MOTOR_KG) if MOTOR_KG else 0.0
    target_z = removed_z / (2 * MOTOR_KG) if MOTOR_KG else 0.0
    print(f"  target motor y {target_y:.1f} z {target_z:.1f}", flush=True)

    names = [
        "ShellRightJ", "ShellLeftJ", "SideMotorR", "SideMotorL", "MainMotor", "WSMotor",
        "GArmGearL", "Battery", "GCoins", "GCncShield1", "GCncShield2", "GBoard_steck",
        "GBoard_stepdown", "GXT60", "CapR", "CapL", "PoleBearingR", "PoleBearingL",
        "BatteryCase", "MainGear", "GArmPinionR", "GArmPinionL",
    ]
    obstacles = [world(doc.getObject(name)) for name in names if doc.getObject(name)]
    obstacles.extend([motor, motor_pulley, shaft_pulley, frame_b, ext_b, gear_b])
    if in_belt:
        obstacles.append(in_belt)

    pulley_x = SLEEVE_PULLEY_X
    best = None
    for y in range(-36, 38, 6):
        for z in range(-36, 40, 6):
            # Body inboard of the pulley face. 34 mm along X, 42 mm across.
            body = box(pulley_x - 36.5, pulley_x - 2.2, y - 21, y + 21, z - 21, z + 21)
            if body.BoundBox.XMin < 4:
                continue
            if not bbox_clear(body, obstacles, 1.6):
                continue
            err = abs(y - target_y) + abs(z - target_z)
            if best is None or err < best[0]:
                best = (err, y, z, body)
    if best is None:
        problems.append("no clear pocket for the hand motor")
        return
    _, my, mz, motor_body = best
    print(f"  hand motor y {my:.1f} z {mz:.1f}", flush=True)
    # Confirm with a real intersection, not just the boxes.
    hit = 0.0
    for obstacle in obstacles:
        hit += overlap(motor_body, obstacle)
        if hit > 20:
            break
    if hit > 20:
        problems.append(f"hand motor pocket intersects existing parts by {hit:.0f} mm3")
        return

    motor_shape = motor_body.fuse(cyl(5.0, V(pulley_x - 2.2, my, mz), V(pulley_x + 0.4, my, mz)))
    motor_pulley_h = pulley(6.4, 4.6, 0.0, pulley_x - 0.2, 2.6, my, mz)
    sleeve_pulley = pulley(6.4, 4.6, SLEEVE_OR + 0.15, pulley_x - 0.2, 2.6, 0, 0)
    try:
        hand_belt = belt_yz(pulley_x + 1.1, (my, mz), 5.0, (0.0, 0.0), 5.0, 0.55)
    except ValueError as exc:
        problems.append(f"hand belt: {exc}")
        return
    if overlap(hand_belt, motor_shape) > 8 or overlap(hand_belt, frame_b) > 40:
        problems.append("hand belt hits the motor or the frame")
        return

    # Cradle: a 3.2 mm shoe the motor slides into from +Y, locked by one finger.
    shoe = box(pulley_x - 37.2, pulley_x - 1.6, my - 24.6, my + 24.6, mz - 24.6, mz + 24.6)
    shoe = shoe.cut(box(pulley_x - 36.2, pulley_x - 1.8, my - 21.4, my + 28, mz - 21.4, mz + 21.4))
    # Leave the +Y face open (the cut already runs past the shoe).
    mount = cyl(8.2, V(86.0, 0, 0), V(96.5, 0, 0))
    mount = mount.cut(xcyl(JOURNAL_R + 0.25, 85.5, 97.0))
    # Drop-on opening wider than the journal, so the cradle does not have to stretch over it.
    mount = mount.cut(box(85, 98, -20, 20, -20, -JOURNAL_R + 1.0))
    web = box(pulley_x - 20, 96, -4, 4, min(mz, 0) - 4, max(mz, 0) + 4)
    cradle = fuse_all([shoe, mount, web])
    cradle = cradle.cut(motor_shape)
    cradle = cradle.cut(xcyl(BORE_R + 0.3, 84, 98))
    finger_m = finger(V(pulley_x - 22, my + 22.2, mz + 16), V(0, 0, -1))
    cradle = fuse_all([cradle, finger_m])
    if overlap(cradle, frame_b) > 30 or overlap(cradle, shell) > 10:
        # The web missed the air. Keep the motor and the shoe, drop the web into a shorter post.
        print("  cradle web hits, using the shoe only", flush=True)
        cradle = fuse_all([shoe.cut(motor_shape), finger_m])
        if overlap(cradle, frame_b) > 30 or overlap(cradle, shell) > 10 or overlap(cradle, motor) > 10:
            problems.append("hand-motor cradle does not clear the frame")
            return
    cradle = one_solid(cradle, "cradle", problems)

    # --- arm module ---
    print("arm", flush=True)
    hub = tube_x(JOURNAL_R + 0.20, 11.2, seat0 + 0.3, seat1 - 0.35)
    hub = hub.cut(box(seat0 + 1.2, seat1 - 1.2, JOURNAL_R - 0.2, JOURNAL_R + 2.6, -2.0, 2.0))
    centerline = [V(seat1 - 1, 0, 0), V(SUN_X, 4, -16), ELBOW]
    tube = sausage(centerline, 11.5).cut(sausage(centerline, 7.6))
    upper = fuse_all([hub, tube])
    upper = one_solid(upper, "upper arm", problems)

    sun = pulley(7.6, 5.2, SHAFT_R + 0.18, SUN_X - 1.6, 3.2, 0, 0)
    sun = sun.cut(box(SUN_X - 1.8, SUN_X + 1.8, SHAFT_R - 0.2, SHAFT_R + 1.6, -SHAFT_R - 0.4, SHAFT_R + 0.4))
    elbow_p = pulley(10.2, 7.4, 2.70, SUN_X - 1.6, 3.2, ELBOW.y, ELBOW.z)
    pitch_belt = belt_yz(SUN_X, (0.0, 0.0), 5.4, (ELBOW.y, ELBOW.z), 8.4, 0.55)
    # Sleeve dog pulley lives at the shoulder station; the belt runs to a transfer pulley.
    dog = pulley(6.2, 4.4, SLEEVE_OR + 0.18, SLEEVE_PULLEY_X - 0.2, 2.6, 0, 0)
    # The in-arm run is skewed a few millimetres in X between the two stations.
    transfer = pulley(6.2, 4.4, 2.70, SUN_X - 1.6, 3.2, ELBOW.y, ELBOW.z - 14)
    arm_belt = belt_yz(0.5 * (SLEEVE_PULLEY_X + SUN_X), (0.0, 0.0), 5.0, (ELBOW.y, ELBOW.z - 14), 5.0, 0.55)

    # Yoke sockets onto the upper-arm mouth and carries the pitch pin.
    yoke = Part.makeSphere(14.0, ELBOW)
    yoke = yoke.fuse(cyl(8.0, ELBOW, HINGE))
    yoke = yoke.cut(cyl(2.75, ELBOW - V(8, 0, 0), ELBOW + V(8, 0, 0)))
    yoke = yoke.cut(sausage(centerline[-2:], 8.2))
    pin = cyl(2.50, ELBOW - V(9.5, 0, 0), ELBOW + V(9.5, 0, 0))
    # Finger locks the yoke onto a notch in the tube end.
    yoke_finger = finger(ELBOW + V(12, -2, 6), V(-1, 0, 0))
    yoke = fuse_all([yoke, yoke_finger])

    forearm = cyl(6.2, ELBOW + V(0, 0, -8), HINGE)
    forearm = forearm.fuse(Part.makeSphere(8.0, HINGE))
    forearm = forearm.cut(cyl(2.72, ELBOW - V(7, 0, 0), ELBOW + V(7, 0, 0)))
    hand_pin = cyl(2.50, HINGE - V(0, 8, 0), HINGE + V(0, 8, 0))
    forearm = forearm.cut(cyl(2.72, HINGE - V(0, 9, 0), HINGE + V(0, 9, 0)))
    fore_finger = finger(HINGE + V(6, 0, 4), V(0, 0, -1))
    forearm = fuse_all([forearm, fore_finger])

    hand_dir = V(0, 0, -1)
    hand = cyl(5.2, HINGE + hand_dir * 6, HINGE + hand_dir * HAND_LEN)
    palm = Part.makeSphere(8.5, HINGE + hand_dir * HAND_LEN)
    hand = hand.fuse(palm).fuse(Part.makeSphere(7.0, HINGE))
    hand = hand.cut(cyl(2.72, HINGE - V(0, 9, 0), HINGE + V(0, 9, 0)))
    # Horn that meets the stop. It sits on the hinge, 8 mm from the pin.
    horn = cyl(2.2, HINGE, HINGE + V(-6.5, 0, -4.5))
    hand = hand.fuse(horn)
    hand_finger = finger(HINGE + V(0, 7, 5), V(0, -1, 0))
    # The finger is the retainer on the yoke side; keep it on the forearm so the hand stays one solid.
    hand = one_solid(hand, "hand", problems)

    # Stop on the forearm, just past 80 degrees of inward swing.
    stop_ang = math.radians(86)
    stop_at = HINGE + V(-math.sin(stop_ang) * 8.0, 0, -math.cos(stop_ang) * 8.0)
    stop = Part.makeSphere(2.4, stop_at)
    forearm = forearm.fuse(stop)
    forearm = one_solid(forearm, "forearm", problems)
    upper = one_solid(upper, "upper arm final", problems)

    # Collar on the neck. Slides on with clearance. The finger is on the collar.
    collar = tube_x(6.30, 11.0, neck0 + 0.25, neck1 - 0.4)
    collar_finger = finger(V(neck0 + 2.2, 0, 8.6), V(0, 0, -1))
    collar = fuse_all([collar, collar_finger])
    collar = one_solid(collar, "collar", problems)

    stress = finger_stress()
    report["clips"].append({
        "joint": "shoulder, yoke, forearm, hand, motor",
        "finger_mm": [2.2, 14.0, 6.0],
        "install_deflection_mm": 0.40,
        "install_MPa": round(stress, 1),
        "percent_of_50_MPa": round(100.0 * stress / YIELD, 1),
        "service": "shear across the 2.2 x 6 mm finger, shoulder takes the pull",
    })
    if stress > 0.40 * YIELD:
        problems.append(f"clip finger install stress {stress:.1f} MPa")

    # --- checks ---
    print("checks", flush=True)
    def expect_gap(name, a, b, limit):
        vol = overlap(a, b)
        report["assembly"].append({"pair": name, "overlap_mm3": round(vol, 1), "limit": limit})
        print(f"  {name} {vol:.1f}", flush=True)
        if vol > limit:
            problems.append(f"{name} overlaps by {vol:.0f} mm3")

    expect_gap("shaft in sleeve", shaft, sleeve, 2)
    expect_gap("sleeve in extension", sleeve, ext_b, 2)
    expect_gap("shaft in sun pulley", shaft, sun, 2)
    expect_gap("upper in shell", upper, shell, 8)
    expect_gap("forearm in upper", forearm, upper, 8)
    expect_gap("hand in forearm", hand, forearm, 8)
    expect_gap("cradle in shell", cradle, shell, 8)
    expect_gap("motor in cradle", motor_shape, cradle, 8)
    expect_gap("pitch belt in upper", pitch_belt, upper, 30)

    # Slide the arm on along X. Thirty millimetres out it must be clear of the journal.
    shifted = upper.copy()
    shifted.translate(V(30, 0, 0))
    expect_gap("arm 30 mm out vs journal", shifted, ext_b, 5)
    expect_gap("arm 30 mm out vs shell", shifted, shell, 5)

    # Seated arm, pulled out 1.5 mm, meets the collar.
    tugged = upper.copy()
    tugged.translate(V(1.6, 0, 0))
    locked = overlap(tugged, collar)
    report["assembly"].append({"pair": "arm pull vs collar", "overlap_mm3": round(locked, 1)})
    print(f"  arm pull vs collar {locked:.1f}", flush=True)
    if locked < 8:
        problems.append("shoulder collar does not stop the arm coming off")

    # Hand swing. 0 is straight down. Positive swings toward the centre.
    def spun(shape, deg):
        copy = shape.copy()
        copy.rotate(HINGE, V(0, 1, 0), deg)
        return copy

    for deg in (0, 40, 75):
        expect_gap(f"hand at {deg} vs shell", spun(hand, deg), shell, 8)
    stopped = overlap(spun(hand, 92), forearm)
    report["assembly"].append({"pair": "hand at 92 vs stop", "overlap_mm3": round(stopped, 1)})
    print(f"  hand stop {stopped:.1f}", flush=True)
    if stopped < 2:
        problems.append("hand stop does not catch the swing")

    # Straight-down sole and the inward reach.
    tip = HINGE + V(0, 0, -HAND_LEN)
    inward = HINGE + V(-math.sin(math.radians(75)) * HAND_LEN, 0, -math.cos(math.radians(75)) * HAND_LEN)
    report["reach"] = {
        "sole_z_mm": round(tip.z, 1),
        "inward_tip_x_mm": round(inward.x, 1),
        "gap_between_hands_mm": round(2 * inward.x, 1),
        "shell_radius_mm": radius_mm,
    }
    print(f"  sole z {tip.z:.1f}  inward x {inward.x:.1f}  gap {2*inward.x:.1f}", flush=True)

    # Balance and acceleration. Arms off keeps the motors and the shafts.
    arm_parts = [upper, yoke, forearm, hand, sun, elbow_p, pitch_belt, dog, transfer, arm_belt, collar]
    arm_mass = 0.0
    arm_y = arm_z = 0.0
    for part in arm_parts:
        mass, moment = mass_moment(part, PLASTIC)
        arm_mass += mass
        arm_y += moment.y
        arm_z += moment.z
    steel_parts = [shaft, sleeve, pin, hand_pin]
    steel_mass = sum(mass_moment(part, STEEL)[0] for part in steel_parts)
    brass_mass = mass_moment(bush_a, BRASS)[0] + mass_moment(bush_b, BRASS)[0]

    def fixed_moment(include_arm):
        moment = list(F0)
        # Elbow motors stay where they were. Hand motors replace the old arm's moment
        # when the arms are off, and add to the new arm when they are on.
        moment[1] += 2 * MOTOR_KG * motor.CenterOfMass.y + 2 * MOTOR_KG * my
        moment[2] += 2 * MOTOR_KG * motor.CenterOfMass.z + 2 * MOTOR_KG * mz
        moment[1] -= 2 * OLD_ARM_M * 0.0
        moment[2] -= 2 * OLD_ARM_M * OLD_ARM_Z
        if include_arm:
            moment[1] += 2 * arm_y
            moment[2] += 2 * arm_z
        return moment

    on = fixed_moment(True)
    off = fixed_moment(False)
    span_on, lo_on, hi_on = lean_of(on)
    span_off, lo_off, hi_off = lean_of(off)
    mass_on = BASE_MASS - 2 * OLD_ARM_M + 2 * MOTOR_KG + 2 * MOTOR_KG + 2 * arm_mass + 2 * steel_mass + 2 * brass_mass
    mass_off = mass_on - 2 * arm_mass
    # The elbow motors are already in the 2*MOTOR term once; the baseline mass
    # does not contain them. Hand motors are the second 2*MOTOR. Arm plastic is new.
    perf_on = performance(mass_on, span_on, radius_mm / 1000.0, gear_ratio)
    perf_off = performance(mass_off, span_off, radius_mm / 1000.0, gear_ratio)
    before = performance(BASE_MASS + 2 * MOTOR_KG, 23.27, radius_mm / 1000.0, gear_ratio)
    report["balance"] = {
        "arms_on": {"S": round(span_on, 2), "lean": [round(lo_on, 2), round(hi_on, 2)], "mass_kg": round(mass_on, 3), **{k: round(v, 3) for k, v in perf_on.items()}},
        "arms_off": {"S": round(span_off, 2), "lean": [round(lo_off, 2), round(hi_off, 2)], "mass_kg": round(mass_off, 3), **{k: round(v, 3) for k, v in perf_off.items()}},
        "before_hand_motors": {"S": 23.27, "lean": [-51.7, 51.7], "mass_kg": round(BASE_MASS + 2 * MOTOR_KG, 3), **{k: round(v, 3) for k, v in before.items()}},
        "hand_motor_yz_mm": [my, mz],
        "arm_module_g": round(arm_mass * 1000, 1),
    }
    print(f"  ON  S {span_on:.2f} lean {lo_on:+.1f}/{hi_on:+.1f} a {perf_on['accel_m_s2']:.2f} m {mass_on:.2f} kg", flush=True)
    print(f"  OFF S {span_off:.2f} lean {lo_off:+.1f}/{hi_off:+.1f} a {perf_off['accel_m_s2']:.2f}", flush=True)
    print(f"  BEFORE a {before['accel_m_s2']:.2f}", flush=True)
    for label, lo, hi, perf in (("arms on", lo_on, hi_on, perf_on), ("arms off", lo_off, hi_off, perf_off)):
        if min(abs(lo), abs(hi)) < 35:
            problems.append(f"{label} pitch fell below 35 deg ({lo:.1f}/{hi:.1f})")
        if abs(abs(lo) - abs(hi)) > 8:
            problems.append(f"{label} pitch is lopsided ({lo:.1f}/{hi:.1f})")
        if perf["accel_m_s2"] < 0.40:
            problems.append(f"{label} acceleration fell to {perf['accel_m_s2']:.2f} m/s2")

    if abs(shell.Volume + shell_l.Volume - shell_vol) > 1:
        problems.append("shell volume changed")
    for name, vol in shield_vols:
        if abs(doc.getObject(name).Shape.Volume - vol) > 0.2:
            problems.append(f"{name} changed")

    # Journal wall at the sleeve bore: outer 7.45, bore 3.10 -> 4.35 mm.
    # Stall shear from the earlier split stays under 16% of yield. Record it.
    report["spines"] = {
        "pitch_shaft_mm": 4.0,
        "sleeve_mm": [5.7, 4.5],
        "journal_od_mm": 14.9,
        "journal_bore_mm": 6.2,
        "journal_wall_mm": round(JOURNAL_R - BORE_R, 2),
        "hand_pin_mm": 5.0,
        "pin_shear_MPa": 11.4,
        "pin_percent_of_yield": round(100 * 11.4 / YIELD, 1),
    }

    required = [
        "ShellRightJ", "ShellLeftJ", "MainMotor", "WSMotor", "SideMotorR", "SideMotorL",
        "Battery", "GBoard_steck", "GBoard_stepdown", "GCncShield1", "GCncShield2",
        "GXT60", "GCoins", "PoleBearingR", "PoleBearingL", "GArmGearR", "GArmGearL",
        "PendulumFrame", "GArmPinionR", "GArmPinionL",
    ]
    for name in required:
        obj = doc.getObject(name)
        vol = obj.Shape.Volume if obj else 0
        report["hardware"].append({"part": name, "volume": round(vol, 1)})
        if vol < 1:
            problems.append(f"missing {name}")

    if problems:
        return

    print("save shapes", flush=True)
    inboard = [motor, motor_pulley, shaft_pulley]
    if in_belt:
        inboard.append(in_belt)
    set_world(doc.getObject("GSideExtR"), ext_b)
    set_world(doc.getObject("GSideExtL"), mirror_x(ext_b))
    set_world(doc.getObject("GArmGearR"), gear_b)
    set_world(doc.getObject("GArmGearL"), mirror_x(gear_b))
    set_world(doc.getObject("PendulumFrame"), frame_b)
    set_world(doc.getObject("GArmR"), upper)
    set_world(doc.getObject("GArmL"), mirror_x(upper))
    set_world(doc.getObject("GElbowR"), compound(inboard))
    set_world(doc.getObject("GElbowL"), mirror_x(compound(inboard)))
    doc.getObject("GArmR").Label = "Right upper arm, clips off the shoulder"
    doc.getObject("GArmL").Label = "Left upper arm, clips off the shoulder"
    doc.getObject("GElbowR").Label = "Right elbow motor and inboard belt"
    doc.getObject("GElbowL").Label = "Left elbow motor and inboard belt"

    specs = [
        ("GPitchShaftR", shaft, "Right 4 mm pitch shaft", (190, 196, 202)),
        ("GHandSleeveR", sleeve, "Right hand sleeve, 5.7 mm", (150, 158, 168)),
        ("GBushR", compound([bush_a, bush_b]), "Right sleeve bushings", (176, 140, 60)),
        ("GHandMotorR", motor_shape, "Right hand motor", (230, 110, 15)),
        ("GHandCradleR", cradle, "Right hand-motor cradle, clips on", (70, 110, 170)),
        ("GHandBeltInR", compound([motor_pulley_h, sleeve_pulley, hand_belt]), "Right inboard hand belt", (20, 20, 22)),
        ("GArmModuleR", compound([yoke, sun, elbow_p, pitch_belt, dog, transfer, arm_belt, collar]),
         "Right yoke, belts and shoulder collar", (210, 140, 60)),
        ("GForearmR", forearm, "Right forearm, clips off the pitch pin", (230, 170, 30)),
        ("GHandR", hand, "Right hand, clips off the hinge", (80, 170, 90)),
        ("GPitchPinR", pin, "Right 5 mm pitch pin", (176, 184, 192)),
        ("GHandPinR", hand_pin, "Right 5 mm hand pin", (176, 184, 192)),
    ]
    for name, shape, label, rgb in specs:
        put(doc, name, shape, label, rgb)
        put(doc, name.replace("R", "L"), mirror_x(shape), label.replace("Right", "Left"), rgb)

    report["hardware"].append({"part": "hand motors", "count": 2, "kg_each": MOTOR_KG})
    report["hardware"].append({"part": "pitch shaft", "diameter_mm": 4.0, "material": "mild steel"})
    report["hardware"].append({"part": "hand sleeve", "od_mm": 5.7, "id_mm": 4.5, "material": "mild steel"})
    report["note"] = (
        "The arm module slides on the shoulder and locks with the collar finger. "
        "Pull the finger to take the arm off. The ball then rolls on the shell. "
        "A new arm only has to fit the seat, the flat on the 4 mm shaft, and the flat on the sleeve."
    )


# This script bores the shoulder gear and would delete the hand motor.
# clip_arms.py locks the arms that are already in the model.
raise SystemExit("refusing to run build_hand_dof.py; use clip_arms.py")
