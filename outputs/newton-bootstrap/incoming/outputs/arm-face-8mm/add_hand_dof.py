"""Add a sideways hand joint, driven from inside the shell.

Three spines share the shoulder, with 0.25 mm of clearance so a seized sleeve
cannot become the pitch shaft:

  pitch shaft     4.0 mm mild steel
  hand sleeve     5.7 mm OD, 4.5 mm ID
  shoulder stub   14.9 mm OD, 6.2 mm bore, from the shell face to the arm clamp

The pitch motor and the hand motor stay inside the shell. The upper arm and
the limb (GArmLink) are separate objects. Deleting those two leaves the stub,
both shafts and both motors, so the ball still rolls and the arms can be
replaced without touching the shell.

A steel mass opposite the hand motor keeps that motor from moving the lean.
The forearm is not the ballast.
"""
import json
import math
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
GEOM = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/hand-dof-nongui.FCStd"
REPORT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/elbow_faces.json"

DENS = 0.85e-6
STEEL = 7.85e-6
MOTOR_KG = 0.22
Y_M, Z_M = 22.0, 3.0
HAND_Y, HAND_Z = -27.0, 21.0
EY, EZ = 22.0, -45.0
F0 = [0.004287932313769741, -22.400881429099528, -9.368433052247847]
A = [0.0, 17.452387645065482, -13.421791320105669]
OLD_ARM_M = 0.003610235320677436
OLD_ARM_Y = 0.0
OLD_ARM_Z = -11.666043103472523

CX = 106.4
PITCH_S, PITCH_E = 5.4, 8.4
FLANGE_S, FLANGE_E = 6.55, 9.55
CORE_S, CORE_E = 5.0, 8.0
ROD = 0.55
OUT_W = 2.60
WALL = 2.45
INNER_RX = 4.35

SHAFT_R = 2.00
SHAFT_X0, SHAFT_X1 = 58.30, 109.00
SLEEVE_IN, SLEEVE_OUT = 2.25, 2.85
SLEEVE_X0, SLEEVE_X1 = 61.10, 104.80
BORE_R = 3.10
STUB_R = 7.45
STUB_X0, STUB_X1 = 97.55, 103.60
ARM_BORE = 7.70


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
    solids = list(shape.Solids) or [shape]
    vol = sum(s.Volume for s in solids)
    if vol < 1e-9:
        return V(), 0.0
    center = sum((s.CenterOfMass * s.Volume for s in solids), V()) * (1.0 / vol)
    return center, vol


def cyl(r, p0, p1):
    axis = p1 - p0
    if axis.Length < 1e-6:
        return Part.makeSphere(r, p0)
    return Part.makeCylinder(r, axis.Length, p0, axis)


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


def fuse_all(parts):
    shape = parts[0]
    for part in parts[1:]:
        shape = shape.fuse(part)
    return shape


def one_solid(shape, name, problems):
    solids = [s for s in shape.Solids if s.isValid() and s.Volume > 1.0]
    print(f"{name} vol {shape.Volume:.1f} solids {len(solids)} valid {shape.isValid()}", flush=True)
    if len(solids) != 1 or not shape.isValid():
        problems.append(f"{name} is not one valid solid")
    return shape


def pulley(r_flange, r_core, r_hole, x0, width, y, z):
    core = Part.makeCylinder(r_core, width - 1.0, V(x0 + 0.5, y, z), V(1, 0, 0))
    flange_a = Part.makeCylinder(r_flange, 0.5, V(x0, y, z), V(1, 0, 0))
    flange_b = Part.makeCylinder(r_flange, 0.5, V(x0 + width - 0.5, y, z), V(1, 0, 0))
    shape = core.fuse(flange_a).fuse(flange_b)
    if r_hole > 0:
        shape = shape.cut(Part.makeCylinder(r_hole, width + 0.6, V(x0 - 0.3, y, z), V(1, 0, 0)))
    return shape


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


def ellipse_wire(center, rx, ry, uy, uz):
    ry = max(ry, rx + 0.35)
    py, pz = -uz, uy
    curve = Part.Ellipse(V(0, 0, 0), ry, rx)
    edge = curve.toShape()
    edge.Placement = App.Placement(
        center,
        App.Rotation(V(0, py, pz), V(1, 0, 0), V(0, uy, uz), "XYZ"),
    )
    return Part.Wire([edge])


def loft_stations(origin, uy, uz, stations):
    wires = [ellipse_wire(origin + V(0, uy, uz) * dist, rx, ry, uy, uz) for dist, rx, ry in stations]
    return Part.makeLoft(wires, True, True)


def ellipsoid(center, rx, ry, rz):
    shape = Part.makeSphere(1.0)
    mtx = App.Matrix()
    mtx.scale(rx, ry, rz)
    shape = shape.transformGeometry(mtx)
    shape.translate(center)
    return shape


def axis_unit():
    length = math.hypot(EY, EZ)
    return length, EY / length, EZ / length


def mechanism_samples():
    length, uy, uz = axis_unit()
    spans = external_tangents((0.0, 0.0), PITCH_S, (EY, EZ), PITCH_E)
    samples = []

    def add(y, z, extra=0.0):
        samples.append((y * uy + z * uz, abs(y * uz - z * uy) + extra))

    for radius, cy, cz in ((FLANGE_S, 0.0, 0.0), (FLANGE_E, EY, EZ)):
        for i in range(96):
            ang = 2.0 * math.pi * i / 96.0
            add(cy + radius * math.cos(ang), cz + radius * math.sin(ang))
    for a, b in spans:
        for i in range(48):
            t = i / 47.0
            add(a[0] * (1 - t) + b[0] * t, a[1] * (1 - t) + b[1] * t, ROD)
    return length, uy, uz, samples


def need_perp(samples, dist, window):
    vals = [perp for dd, perp in samples if abs(dd - dist) <= window]
    return max(vals) if vals else 0.0


def build_arm():
    length, uy, uz, samples = mechanism_samples()
    half_x = OUT_W * 0.5
    ry_floor = FLANGE_E
    for _ in range(12):
        if (half_x / INNER_RX) ** 2 + (FLANGE_E / ry_floor) ** 2 < 0.86:
            break
        ry_floor += 0.25
    stations_d = [length * t for t in (0.07, 0.20, 0.36, 0.52, 0.68, 0.82, 0.94)]
    inner, outer = [], []
    for dist in stations_d:
        t = dist / length
        fade = (1.0 - t) ** 2
        req = max(need_perp(samples, dist, 4.5) + 0.80, ry_floor * (0.55 + 0.45 * t))
        if t < 0.18:
            req = max(req, FLANGE_S + 0.85)
        if t > 0.82:
            req = max(req, ry_floor)
        inner.append((dist, INNER_RX, req))
        outer.append((dist, INNER_RX + WALL + 0.25 * fade, req + WALL + 1.35 * fade + 0.45 * t))
    origin = V(CX, 0, 0)
    arm = fuse_all([
        loft_stations(origin, uy, uz, outer),
        ellipsoid(V(CX, 0, 0), outer[0][1] + 0.15, outer[0][2] + 0.2, outer[0][2] + 0.2),
        ellipsoid(V(CX, EY, EZ), outer[-1][1] + 0.15, outer[-1][2] + 0.35, outer[-1][2] + 0.35),
    ]).cut(fuse_all([
        loft_stations(origin, uy, uz, inner),
        ellipsoid(V(CX, 0, 0), INNER_RX - 0.15, FLANGE_S + 0.95, FLANGE_S + 0.95),
        ellipsoid(V(CX, EY, EZ), INNER_RX - 0.05, ry_floor + 0.15, ry_floor + 0.15),
    ]))
    # Clamp bore for the 14.9 mm stub. It stops before the belt plane.
    bore = Part.makeCylinder(ARM_BORE, 6.5, V(98.0, 0, 0), V(1, 0, 0))
    pin_hole = Part.makeCylinder(3.30, 28.0, V(96.0, EY, EZ), V(1, 0, 0))
    return arm.cut(bore).cut(pin_hole)


def inside(shape, point):
    return shape.isInside(point, 0.02, True)


def skin_problems(arm, band):
    problems = []
    spans = external_tangents((0.0, 0.0), PITCH_S, (EY, EZ), PITCH_E)

    def skin_depth(y, z, sign):
        hits = []
        for step in range(2, 22):
            dx = step * 0.35
            if inside(arm, V(CX + sign * dx, y, z)):
                hits.append(dx)
        if len(hits) < 2:
            return 0.0
        return hits[-1] - hits[0]

    for index, (a, b) in enumerate(spans):
        for frac in (0.25, 0.5, 0.75):
            y = a[0] * (1 - frac) + b[0] * frac
            z = a[1] * (1 - frac) + b[1] * frac
            if inside(arm, V(CX, y, z)):
                problems.append(f"belt span {index} is inside the arm wall")
                break
            if skin_depth(y, z, 1.0) < 1.4 or skin_depth(y, z, -1.0) < 1.4:
                problems.append(f"skin is open over belt span {index}")
                break
    if overlap(band, arm) > 2.0:
        problems.append("pitch belt hits the upper arm")
    return problems


def classify(solid):
    center = solid.CenterOfMass
    box = solid.BoundBox
    vol = solid.Volume
    if vol > 20000:
        return "motor"
    if box.ZMin < -80 or vol > 3000:
        return "forearm"
    if box.XLength > 25 and vol < 800:
        return "shaft"
    if vol < 30 and center.x < 80:
        return "inboard_belt"
    if vol < 90 and center.x > 90:
        return "outboard_belt"
    if abs(center.y) < 4 and abs(center.z) < 4 and center.x < 80 and vol < 500:
        return "shaft_pulley"
    if abs(center.y - Y_M) < 6 and abs(center.z - Z_M) < 8 and center.x < 80 and vol < 500:
        return "motor_pulley"
    return "outboard"


def hand_motor_body():
    body = Part.makeBox(34, 42, 42, V(26, HAND_Y - 21, HAND_Z - 21))
    boss = Part.makeCylinder(5.0, 1.6, V(60.0, HAND_Y, HAND_Z), V(1, 0, 0))
    stub = Part.makeCylinder(2.20, 3.8, V(60.0, HAND_Y, HAND_Z), V(1, 0, 0))
    return body.fuse(boss).fuse(stub)


def sleeve_shape():
    tube = Part.makeCylinder(SLEEVE_OUT, SLEEVE_X1 - SLEEVE_X0, V(SLEEVE_X0, 0, 0), V(1, 0, 0))
    flanges = pulley(6.15, 4.55, 0.0, SLEEVE_X0, 2.40, 0.0, 0.0)
    shape = tube.fuse(flanges)
    return shape.cut(Part.makeCylinder(SLEEVE_IN, SLEEVE_X1 - SLEEVE_X0 + 1.2, V(SLEEVE_X0 - 0.6, 0, 0), V(1, 0, 0)))


def takeoff_pulley():
    # Rides on the sleeve with clearance, so it leaves with the arm.
    return pulley(5.15, 4.15, SLEEVE_OUT + 0.10, 103.15, 1.80, 0.0, 0.0)


def outboard_pitch():
    x0 = CX - OUT_W * 0.5
    sun = pulley(FLANGE_S, CORE_S, SHAFT_R + 0.20, x0, OUT_W, 0.0, 0.0)
    elbow_p = pulley(FLANGE_E, CORE_E, 3.05, x0, OUT_W, EY, EZ)
    band = belt(CX, (0.0, 0.0), PITCH_S, (EY, EZ), PITCH_E, ROD)
    return sun, elbow_p, band


def clevis_and_pins():
    pin = Part.makeCylinder(2.80, 11.4, V(104.6, EY, EZ), V(1, 0, 0))
    hub = Part.makeCylinder(6.2, 4.2, V(108.3, EY, EZ), V(1, 0, 0))
    hub = hub.cut(Part.makeCylinder(3.15, 5.0, V(107.9, EY, EZ), V(1, 0, 0)))
    leg = cyl(3.6, V(110.2, EY, EZ), V(109.2, EY, -62.0))
    swing_hub = Part.makeCylinder(6.0, 8.0, V(109.2, 18.0, -66.0), V(0, 1, 0))
    swing_hub = swing_hub.cut(Part.makeCylinder(2.75, 10.0, V(109.2, 17.0, -66.0), V(0, 1, 0)))
    swing_pin = Part.makeCylinder(2.50, 22.0, V(109.2, 11.0, -66.0), V(0, 1, 0))
    clevis = hub.fuse(leg).fuse(swing_hub)
    return clevis, pin, swing_pin


def forearm(length, bulk, toe):
    x_hub, z_hub, y_hub = 109.2, -66.0, 22.0
    # Ears reach below the clevis hub so the crossbar can join them without
    # touching the hub. The pin hole is larger than the 5 mm pin.
    ear_a = Part.makeCylinder(8.0, 5.0, V(x_hub, 12.0, z_hub), V(0, 1, 0))
    ear_b = Part.makeCylinder(8.0, 5.0, V(x_hub, 27.0, z_hub), V(0, 1, 0))
    bar = Part.makeCylinder(2.6, 18.0, V(x_hub, 13.0, z_hub - 10.2), V(0, 1, 0))
    hole = Part.makeCylinder(2.75, 24.0, V(x_hub, 10.0, z_hub), V(0, 1, 0))
    knuckle = ear_a.fuse(ear_b).fuse(bar).cut(hole)
    radii = ((3.4, 4.5), (2.9, 3.7), (2.5, 3.1), (2.4, 3.0), (2.8, 3.6))
    sections = []
    for index, (rx, ry) in enumerate(radii):
        dist = length * index / (len(radii) - 1)
        sections.append((dist, max(2.2, rx * bulk), max(2.7, ry * bulk)))
    bone = loft_stations(V(x_hub, y_hub, z_hub - 9.0), 0.0, -1.0, sections)
    z_end = z_hub - 9.0 - length
    heel = ellipsoid(V(x_hub, y_hub + toe * 0.25, z_end + 1.2), 3.3 * bulk, 4.4 * bulk, 4.6 * bulk)
    toe_shape = ellipsoid(V(x_hub, y_hub + toe, z_end - 2.6 * bulk), 2.5 * bulk, 3.3 * bulk, 3.0 * bulk)
    return fuse_all([knuckle, bone, heel, toe_shape])


def hand_out_belt():
    # Quarter turn: the sleeve pulley's axis is X, the hand hinge's axis is Y.
    points = [
        V(104.4, 0.0, 4.9),
        V(104.4, 14.0, -6.0),
        V(107.5, 22.0, -30.0),
        V(109.2, 22.0, -59.6),
    ]
    shape = cyl(0.50, points[0], points[1])
    for a, b in zip(points[1:], points[2:]):
        shape = shape.fuse(cyl(0.50, a, b))
    return shape


def scale_about(shape, factor):
    if factor > 0.98:
        return shape
    center, _ = com_of(shape)
    moved = shape.copy()
    moved.translate(-center)
    mtx = App.Matrix()
    scale = factor ** (1.0 / 3.0)
    mtx.scale(scale, scale, scale)
    moved = moved.transformGeometry(mtx)
    moved.translate(center)
    return moved


def free_of(box, blockers):
    shape = box
    for solid in blockers:
        if separated(shape, solid):
            continue
        shape = shape.cut(solid)
        if shape.Volume < 50:
            break
    return shape


def choose_weight(obstacles, motor):
    """Steel left in the cavities opposite the hand motor."""
    target = V(-MOTOR_KG * HAND_Y, -MOTOR_KG * HAND_Z, 0)
    blockers = [solid for _, solid in obstacles] + [motor]
    boxes = [
        Part.makeBox(22, 34, 28, V(46, 12, -48)),
        Part.makeBox(20, 18, 16, V(46, 42, -12)),
        Part.makeBox(18, 16, 18, V(24, 48, 8)),
        Part.makeBox(16, 20, 14, V(48, 20, -60)),
    ]
    pieces = []
    for index, box in enumerate(boxes):
        shape = free_of(box, blockers + [piece for piece, _, _, _ in pieces])
        center, vol = com_of(shape)
        mass = vol * STEEL
        print(f"cavity {index} keeps {mass:.3f} kg at {center.y:.0f},{center.z:.0f}", flush=True)
        if mass < 0.008 or not shape.isValid():
            continue
        pieces.append((shape, mass, center.y, center.z))
    remaining = target
    chosen = []
    for shape, mass, y, z in pieces:
        moment = V(mass * y, mass * z, 0)
        best_f, best_err = 0.0, remaining.Length
        for step in range(1, 11):
            factor = step / 10.0
            err = (remaining - moment * factor).Length
            if err + 1e-6 < best_err:
                best_err = err
                best_f = factor
        if best_f > 0:
            remaining = remaining - moment * best_f
            chosen.append(scale_about(shape, best_f))
            print(f"  use {best_f:.1f}, residual moment {remaining.Length:.2f}", flush=True)
    if not chosen:
        return None, 0.0, 0.0, 0.0
    shape = fuse_all(chosen) if len(chosen) > 1 else chosen[0]
    center, vol = com_of(shape)
    print(
        f"weight {vol * STEEL:.3f} kg at {center.y:.1f},{center.z:.1f}"
        f"  target {target.x:.2f},{target.y:.2f}",
        flush=True,
    )
    return shape, vol * STEEL, center.y, center.z


def add_yz(hand_y, hand_z, plastic, arm_y, arm_z, mass, wy, wz):
    ey, ez = plastic
    add_y = 2 * MOTOR_KG * (Y_M + hand_y) + 2 * (ey + arm_y) + 2 * mass * wy
    add_z = 2 * MOTOR_KG * (Z_M + hand_z) + 2 * (ez + arm_z) + 2 * mass * wz
    return add_y, add_z


def main():
    problems = []
    print("building the arm", flush=True)
    arm = build_arm()
    one_solid(arm, "arm", problems)
    sun, elbow_p, band = outboard_pitch()
    skin = skin_problems(arm, band)
    if skin:
        problems.extend(skin)
        print("pitch belt skin", skin, flush=True)

    print("opening the ball", flush=True)
    doc = App.openDocument(PATH)
    try:
        finish(doc, arm, sun, elbow_p, band, problems)
    finally:
        App.closeDocument(doc.Name)


def finish(doc, arm, sun, elbow_p, band, problems):
    shell = world(doc.getObject("ShellRightJ"))
    shell_l = world(doc.getObject("ShellLeftJ"))
    shell_vol = (shell.Volume, shell_l.Volume)
    frame0 = world(doc.getObject("PendulumFrame"))
    groups = {}
    for solid in world(doc.getObject("GElbowR")).Solids:
        groups.setdefault(classify(solid), []).append(solid)
        print(f"  old {classify(solid)} {solid.Volume:.1f}", flush=True)
    for key, count in (("motor", 1), ("motor_pulley", 1), ("shaft_pulley", 1), ("inboard_belt", 2)):
        if len(groups.get(key, [])) != count:
            problems.append(f"expected {count} {key}")
    if problems:
        give_up(problems)
        return

    motor = groups["motor"][0]
    motor_pulley = groups["motor_pulley"][0]
    shaft_pulley = groups["shaft_pulley"][0].cut(
        Part.makeCylinder(SHAFT_R + 0.20, 4.0, V(57.9, 0, 0), V(1, 0, 0))
    )
    in_belt = groups["inboard_belt"][0].fuse(groups["inboard_belt"][1])
    shaft = Part.makeCylinder(SHAFT_R, SHAFT_X1 - SHAFT_X0, V(SHAFT_X0, 0, 0), V(1, 0, 0))
    sleeve = sleeve_shape()
    hand = hand_motor_body()
    main = world(doc.getObject("MainMotor"))
    shaved = overlap(hand, main)
    print(f"hand motor meets the roll motor by {shaved:.0f} mm3", flush=True)
    if shaved > 2000:
        problems.append("hand motor is inside the roll motor")
    elif shaved > 1:
        hand = hand.cut(main)
    shell_hit = overlap(hand, shell)
    print(f"hand motor meets the shell by {shell_hit:.1f} mm3", flush=True)
    if shell_hit > 1:
        hand = hand.cut(shell)
    hand_pulley = pulley(6.15, 4.55, 2.45, SLEEVE_X0, 2.40, HAND_Y, HAND_Z)
    hand_belt = belt(62.30, (0.0, 0.0), 5.05, (HAND_Y, HAND_Z), 5.05, 0.45)
    obstacles = []
    for name in (
        "PendulumFrame", "ShellRightJ", "GElbowR", "SideMotorR", "MainMotor",
        "GArmGearR", "CapR", "GCncShield1", "GCncShield2", "GBoard_stepdown", "GIntegralCaseBody",
    ):
        obstacles.append((name, world(doc.getObject(name))))
    # The old elbow compound still fills the forearm. The weight only has to
    # miss the motor, which stays. Swap that obstacle for the pitch motor solid.
    obstacles = [(name, motor if name == "GElbowR" else solid) for name, solid in obstacles]
    weight, mass_w, wy, wz = choose_weight(obstacles, hand)
    if weight is not None and overlap(weight, shell) > 1:
        weight = weight.cut(shell)
    if weight is None:
        problems.append("no room for the hand-motor balance weight")
        mass_w, wy, wz = 0.0, 0.0, 0.0
        weight = Part.makeSphere(0.1)

    clevis, pin, swing_pin = clevis_and_pins()
    takeoff = takeoff_pulley()
    out_belt = hand_out_belt()
    if overlap(out_belt, arm) > 8:
        print(f"hand belt in the arm {overlap(out_belt, arm):.1f}, opening a channel", flush=True)
        channel = hand_out_belt()
        # A wider copy of the same path.
        channel = Part.makeBox(0.1, 0.1, 0.1, V(0, 0, 0))
        points = [V(104.4, 0.0, 4.9), V(104.4, 14.0, -6.0), V(107.5, 22.0, -30.0), V(109.2, 22.0, -59.6)]
        channel = cyl(1.5, points[0], points[1])
        for a, b in zip(points[1:], points[2:]):
            channel = channel.fuse(cyl(1.5, a, b))
        opened = arm.cut(channel)
        opened_skin = skin_problems(opened, band)
        if opened_skin:
            print("channel would open the pitch belt, belt stays outside the cut", flush=True)
        else:
            arm = opened
            one_solid(arm, "arm channel", problems)

    center, vol = com_of(arm)
    arm_y = vol * DENS * center.y - OLD_ARM_M * OLD_ARM_Y
    arm_z = vol * DENS * center.z - OLD_ARM_M * OLD_ARM_Z
    fixed_link = [sun, elbow_p, band, pin, clevis, swing_pin, takeoff, out_belt]
    inboard = [motor_pulley, shaft_pulley, in_belt, shaft, sleeve, hand_pulley, hand_belt]
    base_y, base_z = plastic_moment(inboard + fixed_link)

    best = None
    for length in (70, 86, 100, 114):
        for bulk in (0.90, 1.10, 1.30):
            for toe in (-2.5, 0.0, 2.5):
                fore = forearm(length, bulk, toe)
                ey, ez = plastic_moment([fore])
                span, lo, hi = lean_of(*add_yz(
                    HAND_Y, HAND_Z, (base_y + ey, base_z + ez), arm_y, arm_z, mass_w, wy, wz
                ))
                err = abs(span - 23.32) + abs(lo + 51.70) + abs(hi - 51.70)
                if best is None or err < best[0]:
                    best = (err, length, bulk, toe, span, lo, hi)
    err, length, bulk, toe, span, lo, hi = best
    print(f"coarse L {length:.0f} bulk {bulk:.2f} toe {toe:.1f} S {span:.2f} lean {lo:+.2f}/{hi:+.2f} err {err:.2f}", flush=True)
    for length2 in (length - 8, length, length + 8):
        for bulk2 in (bulk - 0.10, bulk, bulk + 0.10):
            for toe2 in (toe - 2.5, toe, toe + 2.5):
                if length2 < 40 or bulk2 < 0.7:
                    continue
                fore = forearm(length2, bulk2, toe2)
                ey, ez = plastic_moment([fore])
                span2, lo2, hi2 = lean_of(*add_yz(
                    HAND_Y, HAND_Z, (base_y + ey, base_z + ez), arm_y, arm_z, mass_w, wy, wz
                ))
                err2 = abs(span2 - 23.32) + abs(lo2 + 51.70) + abs(hi2 - 51.70)
                if err2 < err:
                    err, length, bulk, toe, span, lo, hi = err2, length2, bulk2, toe2, span2, lo2, hi2
    fore = forearm(length, bulk, toe)
    one_solid(fore, "forearm", problems)
    ey, ez = plastic_moment([fore])
    span, lo, hi = lean_of(*add_yz(
        HAND_Y, HAND_Z, (base_y + ey, base_z + ez), arm_y, arm_z, mass_w, wy, wz
    ))
    bare_y, bare_z = plastic_moment(inboard)
    bare_span, bare_lo, bare_hi = lean_of(*add_yz(
        HAND_Y, HAND_Z, (bare_y, bare_z),
        -OLD_ARM_M * OLD_ARM_Y, -OLD_ARM_M * OLD_ARM_Z,
        mass_w, wy, wz,
    ))
    print(f"ARMS ON  S {span:.2f} lean {lo:+.2f}/{hi:+.2f}", flush=True)
    print(f"ARMS OFF S {bare_span:.2f} lean {bare_lo:+.2f}/{bare_hi:+.2f}", flush=True)
    if min(abs(bare_lo), abs(bare_hi)) < 45 or bare_span < 18:
        problems.append(f"arms-off drive is S {bare_span:.1f}, lean {bare_lo:.1f}/{bare_hi:.1f}")

    print("boring the shoulder", flush=True)
    ext = world(doc.getObject("GSideExtR"))
    stub = Part.makeCylinder(STUB_R, STUB_X1 - STUB_X0, V(STUB_X0, 0, 0), V(1, 0, 0))
    ext = ext.fuse(stub).cut(Part.makeCylinder(BORE_R, 40.0, V(70.0, 0, 0), V(1, 0, 0)))
    one_solid(ext, "extension", problems)
    if overlap(ext, shell) > 5:
        problems.append("shoulder stub hits the shell")
    if not inside(ext, V(91.5, 0, 6.0)) or not inside(ext, V(101.0, 0, 6.0)):
        problems.append("shoulder wall is missing")
    if inside(ext, V(101.0, 0, 0)):
        problems.append("shoulder bore is blocked")

    gear = world(doc.getObject("GArmGearR"))
    gear = gear.cut(Part.makeCylinder(3.15, 34.0, V(65.2, 0, 0), V(1, 0, 0)))
    if len([s for s in gear.Solids if s.Volume > 1]) != 1:
        bridge = Part.makeCylinder(8.0, 4.0, V(66.2, 0, 0), V(1, 0, 0)).cut(
            Part.makeCylinder(3.20, 5.0, V(65.6, 0, 0), V(1, 0, 0))
        )
        gear = gear.fuse(bridge)
    one_solid(gear, "gear", problems)

    bay = Part.makeBox(36.5, 44.6, 44.6, V(25.0, HAND_Y - 22.3, HAND_Z - 22.3))
    pocket = Part.makeCylinder(7.4, 3.6, V(60.7, 0, 0), V(1, 0, 0))
    motor_pocket = Part.makeCylinder(7.2, 3.6, V(60.7, HAND_Y, HAND_Z), V(1, 0, 0))
    axle = Part.makeCylinder(3.15, 22.0, V(58.0, 0, 0), V(1, 0, 0))
    fat = belt(62.30, (0.0, 0.0), 5.05, (HAND_Y, HAND_Z), 5.05, 1.55)
    cutter = fuse_all([bay, pocket, motor_pocket, axle, fat])
    cutter = cutter.fuse(mirror_x(cutter))
    frame = frame0.cut(cutter)
    one_solid(frame, "frame", problems)
    for point, want in (
        (V(32, 12, 46.5), True),
        (V(32, 18, 46.5), False),
        (V(-2, 36, 35.4), True),
        (V(-2, 36, 41.4), False),
    ):
        if inside(frame, point) != want:
            problems.append(f"coil sample {point} changed")

    link_parts = [sun, elbow_p, band, pin, clevis, swing_pin, takeoff, out_belt, fore]
    link = Part.makeCompound(link_parts)
    drive_groups = []

    def take(name, shape, rgb):
        drive_groups.append({"name": name, "faces": len(shape.Faces), "rgb": list(rgb)})
        return shape

    drive = Part.makeCompound([
        take("pitch motor", motor, (230, 110, 15)),
        take("pitch pulley", motor_pulley, (45, 45, 48)),
        take("pitch belt", in_belt, (20, 20, 22)),
        take("shaft pulley", shaft_pulley, (45, 45, 48)),
        take("pitch shaft", shaft, (190, 196, 202)),
        take("hand motor", hand, (230, 110, 15)),
        take("hand pulley", hand_pulley, (45, 45, 48)),
        take("hand belt", hand_belt, (20, 20, 22)),
        take("hand sleeve", sleeve, (150, 158, 168)),
    ])

    pairs = {
        "shaft in sleeve": overlap(shaft, sleeve),
        "sleeve in extension": overlap(sleeve, ext),
        "shaft in extension": overlap(shaft, ext),
        "sleeve in gear": overlap(sleeve, gear),
        "stub in arm": overlap(ext, arm),
        "arm in shell": overlap(arm, shell),
        "link in shell": overlap(link, shell),
        "hand in shell": overlap(hand, shell),
        "hand in roll motor": overlap(hand, main),
        "weight in shell": overlap(weight, shell),
        "forearm in clevis": overlap(fore, clevis),
        "pin in pulley": overlap(pin, elbow_p),
    }
    for name, vol in pairs.items():
        print(f"{name} {vol:.2f}", flush=True)
        if vol > 8:
            problems.append(f"{name} overlaps by {vol:.0f}")
    if abs(shell.Volume - shell_vol[0]) > 1 or abs(shell_l.Volume - shell_vol[1]) > 1:
        problems.append("shell volume changed")
    for name in ("GCncShield1", "GCncShield2"):
        shape = doc.getObject(name).Shape
        box = shape.BoundBox
        dims = (box.XLength, box.YLength, box.ZLength)
        print(f"{name} {shape.Volume:.1f} {dims[0]:.1f}x{dims[1]:.1f}x{dims[2]:.1f}", flush=True)
        if abs(shape.Volume - 13659.8) > 0.2 or any(abs(a - b) > 0.2 for a, b in zip(dims, (66.0, 24.0, 9.8))):
            problems.append(f"{name} changed size")
    if problems:
        give_up(problems)
        return

    set_world(doc.getObject("GSideExtR"), ext)
    set_world(doc.getObject("GSideExtL"), mirror_x(ext))
    set_world(doc.getObject("GArmGearR"), gear)
    set_world(doc.getObject("GArmGearL"), mirror_x(gear))
    set_world(doc.getObject("PendulumFrame"), frame)
    set_world(doc.getObject("GArmR"), arm)
    set_world(doc.getObject("GArmL"), mirror_x(arm))
    set_world(doc.getObject("GElbowR"), drive)
    set_world(doc.getObject("GElbowL"), mirror_x(drive))
    for name, shape in (
        ("GArmLinkR", link),
        ("GArmLinkL", mirror_x(link)),
        ("GHandMassR", weight),
        ("GHandMassL", mirror_x(weight)),
    ):
        obj = doc.getObject(name) or doc.addObject("Part::Feature", name)
        obj.Shape = shape
        obj.purgeTouched()
    doc.getObject("GArmR").Label = "Right upper arm. Safe to delete and replace. Clamps on the 14.9 mm stub."
    doc.getObject("GArmL").Label = "Left upper arm. Safe to delete and replace. Clamps on the 14.9 mm stub."
    doc.getObject("GArmLinkR").Label = "Right hand and forearm. Safe to delete and replace. Pitch shaft 4.0 mm, sleeve 5.7 mm."
    doc.getObject("GArmLinkL").Label = "Left hand and forearm. Safe to delete and replace. Pitch shaft 4.0 mm, sleeve 5.7 mm."
    doc.getObject("GElbowR").Label = "Right arm drives, inside the shell. 4 mm shaft and 5.7 mm sleeve."
    doc.getObject("GElbowL").Label = "Left arm drives, inside the shell. 4 mm shaft and 5.7 mm sleeve."
    doc.getObject("GSideExtR").Label = "Right shoulder stub, 14.9 mm OD, 6.2 mm bore. The arm clamps on this."
    doc.getObject("GSideExtL").Label = "Left shoulder stub, 14.9 mm OD, 6.2 mm bore. The arm clamps on this."
    doc.getObject("GHandMassR").Label = "Steel balance for the right hand motor, so the ball still leans with the arms off."
    doc.getObject("GHandMassL").Label = "Steel balance for the left hand motor, so the ball still leans with the arms off."

    report = {
        "faces": drive_groups,
        "forearm_length_mm": length,
        "forearm_bulk": round(bulk, 2),
        "forearm_toe_mm": toe,
        "S": round(span, 2),
        "lean": [round(lo, 2), round(hi, 2)],
        "arms_off_S": round(bare_span, 2),
        "arms_off_lean": [round(bare_lo, 2), round(bare_hi, 2)],
        "hand_motor_yz": [HAND_Y, HAND_Z],
        "balance_kg": round(mass_w, 4),
        "balance_yz": [round(wy, 2), round(wz, 2)],
        "restore_faces": {},
        "shell_volume": round(shell_vol[0], 1),
    }
    with open(REPORT, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    for obj in doc.Objects:
        if hasattr(obj, "purgeTouched"):
            obj.purgeTouched()
    doc.purgeTouched()
    doc.saveAs(GEOM)
    print("SAVED", GEOM, flush=True)


def give_up(problems):
    print("NOT SAVED", flush=True)
    for item in problems:
        print(" -", item, flush=True)


main()
