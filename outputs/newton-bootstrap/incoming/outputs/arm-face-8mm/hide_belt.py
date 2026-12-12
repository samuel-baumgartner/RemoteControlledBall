"""Hide the elbow belt inside the upper arm, and replace the box limbs.

The elbow motor and its belt stay inside the shell. The belt from the inner
shaft to the elbow moves into a closed pocket in the upper arm, on the same
pitch radii as before, so the belt length still does not change when the
shoulder turns. The upper arm and forearm are tapered limbs. The forearm
stays a separate solid so the elbow can still move.

The pocket is closed. A shaft hole at the shoulder and a pin hole at the
elbow are the only openings, and neither one shows the belt. The rounded
ends need support if this arm is printed; the pocket is not a support-free
trick.
"""
import json
import math
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
GEOM = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/hidden-belt-nongui.FCStd"
REPORT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/elbow_faces.json"

DENS = 0.85e-6
MOTOR_KG = 0.22
Y_M = 22.0
Z_M = 3.0
EY = 22.0
EZ = -45.0
F0 = [0.004287932313769741, -22.400881429099528, -9.368433052247847]
A = [0.0, 17.452387645065482, -13.421791320105669]
OLD_ARM_M = 0.003610235320677436
OLD_ARM_Y = 0.0
OLD_ARM_Z = -11.666043103472523

CX = 106.4
PITCH_S = 5.4
PITCH_E = 8.4
FLANGE_S = 6.55
FLANGE_E = 9.55
CORE_S = 5.0
CORE_E = 8.0
ROD = 0.55
OUT_W = 2.60
HEAD_END = 103.85
WALL = 2.45
INNER_RX = 4.35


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
        return solids[0] if solids else shape
    return solids[0]


def pulley(r_flange, r_core, r_hole, x0, width, y, z):
    core = Part.makeCylinder(r_core, width - 1.0, V(x0 + 0.5, y, z), V(1, 0, 0))
    flange_a = Part.makeCylinder(r_flange, 0.5, V(x0, y, z), V(1, 0, 0))
    flange_b = Part.makeCylinder(r_flange, 0.5, V(x0 + width - 0.5, y, z), V(1, 0, 0))
    shape = core.fuse(flange_a).fuse(flange_b)
    if r_hole > 0:
        shape = shape.cut(Part.makeCylinder(r_hole, width + 0.4, V(x0 - 0.2, y, z), V(1, 0, 0)))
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
    wires = []
    for dist, rx, ry in stations:
        center = origin + V(0, uy, uz) * dist
        wires.append(ellipse_wire(center, rx, ry, uy, uz))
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
    """(distance along the arm, perpendicular radius) that the pocket must clear."""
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


def build_arm(bore_r):
    length, uy, uz, samples = mechanism_samples()
    half_x = OUT_W * 0.5
    # The flange is a disk of thickness OUT_W. Its rim has to sit inside the
    # elliptical pocket, not merely inside the mid-plane radius.
    ry_floor = FLANGE_E
    for _ in range(12):
        if (half_x / INNER_RX) ** 2 + (FLANGE_E / ry_floor) ** 2 < 0.86:
            break
        ry_floor += 0.25
    stations_d = [length * t for t in (0.07, 0.20, 0.36, 0.52, 0.68, 0.82, 0.94)]
    inner = []
    outer = []
    for dist in stations_d:
        t = dist / length
        fade = (1.0 - t) ** 2
        req = max(need_perp(samples, dist, 4.5) + 0.80, ry_floor * (0.55 + 0.45 * t))
        if t < 0.18:
            req = max(req, FLANGE_S + 0.85)
        if t > 0.82:
            req = max(req, ry_floor)
        inner_ry = req
        outer_ry = req + WALL + 1.35 * fade + 0.45 * t
        inner_rx = INNER_RX
        outer_rx = INNER_RX + WALL + 0.25 * fade
        inner.append((dist, inner_rx, inner_ry))
        outer.append((dist, outer_rx, outer_ry))
    origin = V(CX, 0, 0)
    outer_loft = loft_stations(origin, uy, uz, outer)
    inner_loft = loft_stations(origin, uy, uz, inner)
    shoulder = ellipsoid(V(CX, 0, 0), outer[0][1] + 0.15, outer[0][2] + 0.2, outer[0][2] + 0.2)
    elbow_cap = ellipsoid(V(CX, EY, EZ), outer[-1][1] + 0.15, outer[-1][2] + 0.35, outer[-1][2] + 0.35)
    void_s = ellipsoid(V(CX, 0, 0), INNER_RX - 0.15, FLANGE_S + 0.95, FLANGE_S + 0.95)
    void_e = ellipsoid(V(CX, EY, EZ), INNER_RX - 0.05, ry_floor + 0.15, ry_floor + 0.15)
    arm = fuse_all([outer_loft, shoulder, elbow_cap]).cut(fuse_all([inner_loft, void_s, void_e]))
    bore = Part.makeCylinder(bore_r, 6.4, V(98.6, 0, 0), V(1, 0, 0))
    pin_hole = Part.makeCylinder(3.30, 28.0, V(96.0, EY, EZ), V(1, 0, 0))
    arm = arm.cut(bore).cut(pin_hole)
    return arm, inner, outer, ry_floor


def belt_parts():
    x0 = CX - OUT_W * 0.5
    sun = pulley(FLANGE_S, CORE_S, 1.15, x0, OUT_W, 0.0, 0.0)
    elbow_p = pulley(FLANGE_E, CORE_E, 3.05, x0, OUT_W, EY, EZ)
    band = belt(CX, (0.0, 0.0), PITCH_S, (EY, EZ), PITCH_E, ROD)
    return sun, elbow_p, band


def inside(shape, point):
    return shape.isInside(point, 0.02, True)


def skin_problems(arm, band):
    problems = []
    length, uy, uz, samples = mechanism_samples()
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
            out_depth = skin_depth(y, z, 1.0)
            in_depth = skin_depth(y, z, -1.0)
            print(f"span {index} at {frac:.2f} skin out {out_depth:.1f} in {in_depth:.1f}", flush=True)
            if out_depth < 1.4:
                problems.append(f"outboard skin is open over belt span {index}")
                break
            if in_depth < 1.4:
                problems.append(f"inboard skin is open over belt span {index}")
                break
    if inside(arm, V(CX, 0.72 * FLANGE_S, 0.0)):
        problems.append("sun pulley pocket is solid")
    if not inside(arm, V(CX, FLANGE_S + WALL - 0.2, 0.0)):
        problems.append("shoulder wall does not cover the sun pulley")
    if inside(arm, V(CX, EY + 0.72 * FLANGE_E, EZ)):
        problems.append("elbow pulley pocket is solid")
    if not inside(arm, V(CX, EY, EZ - (FLANGE_E + WALL - 0.25))):
        problems.append("elbow wall does not cover the pulley")
    if overlap(band, arm) > 2.0:
        problems.append(f"belt hits the arm by {overlap(band, arm):.1f} mm3")
    verts = arm.tessellate(0.4)[0]
    min_r = min(p.Length for p in verts)
    min_x = min(p.x for p in verts)
    print(f"arm surface min r {min_r:.2f} min x {min_x:.2f}", flush=True)
    if min_r < 98.0 or min_x < 99.0:
        problems.append("upper arm reaches the shell")
    return problems, min_x


def max_x_at(shape, y, z):
    lo, hi = 90.0, 140.0
    if not inside(shape, V(lo, y, z)):
        return None
    while hi - lo > 0.15:
        mid = 0.5 * (lo + hi)
        if inside(shape, V(mid, y, z)):
            lo = mid
        else:
            hi = mid
    return lo


def forearm(length, bulk, toe, x_hub, hub_r):
    bone_x = x_hub + hub_r * 0.42
    sections = []
    radii = ((3.4, 4.5), (2.9, 3.7), (2.5, 3.1), (2.4, 3.0), (2.8, 3.6))
    for index, (rx, ry) in enumerate(radii):
        dist = length * index / (len(radii) - 1)
        sections.append((dist, max(2.2, rx * bulk), max(2.7, ry * bulk)))
    bone = loft_stations(V(bone_x, EY, EZ), 0.0, -1.0, sections)
    hub = Part.makeCylinder(hub_r, 5.0, V(x_hub, EY, EZ), V(1, 0, 0))
    nose = Part.makeCone(hub_r, hub_r * 0.42, 3.4, V(x_hub + 5.0, EY, EZ), V(1, 0, 0))
    hole = Part.makeCylinder(3.20, 14.0, V(x_hub - 0.4, EY, EZ), V(1, 0, 0))
    knuckle = hub.fuse(nose).cut(hole)
    z_end = EZ - length
    heel = ellipsoid(
        V(bone_x, EY + toe * 0.25, z_end + 1.2),
        3.3 * bulk, 4.4 * bulk, 4.6 * bulk,
    )
    toe_shape = ellipsoid(
        V(bone_x, EY + toe, z_end - 2.6 * bulk),
        2.5 * bulk, 3.3 * bulk, 3.0 * bulk,
    )
    limb = fuse_all([knuckle, bone, heel, toe_shape])
    axle = Part.makeCylinder(3.20, (bone_x + 6.0) - (x_hub - 0.5), V(x_hub - 0.5, EY, EZ), V(1, 0, 0))
    return limb.cut(axle)


def score_of(arm_y, arm_z, base_y, base_z, fore):
    ey, ez = plastic_moment([fore])
    add_y = 2 * MOTOR_KG * Y_M + 2 * (base_y + ey) + 2 * arm_y
    add_z = 2 * MOTOR_KG * Z_M + 2 * (base_z + ez) + 2 * arm_z
    span, lo, hi = lean_of(add_y, add_z)
    err = abs(span - 23.32) + abs(lo + 51.70) + abs(hi - 51.70)
    return span, lo, hi, err


def search_forearm(arm, arm_y, arm_z, base_y, base_z, hub_r):
    x_tip = max_x_at(arm, EY, EZ)
    x_hub = (x_tip or (CX + 7.0)) + 1.25
    best = None
    trials = []
    for length in (36, 52, 68, 84, 100, 116):
        for bulk in (0.80, 1.00, 1.20, 1.40):
            for toe in (-5.0, 0.0, 5.0):
                trials.append((length, bulk, toe))
    print(f"forearm search {len(trials)}  hub x {x_hub:.2f}", flush=True)
    for length, bulk, toe in trials:
        fore = forearm(length, bulk, toe, x_hub, hub_r)
        span, lo, hi, err = score_of(arm_y, arm_z, base_y, base_z, fore)
        if best is None or err < best[0]:
            best = (err, length, bulk, toe, span, lo, hi)
    err, length, bulk, toe, span, lo, hi = best
    print(f"coarse L {length:.0f} bulk {bulk:.2f} toe {toe:.0f} S {span:.2f} lean {lo:+.2f}/{hi:+.2f} err {err:.3f}", flush=True)
    for length2 in (length - 8, length - 4, length, length + 4, length + 8):
        for bulk2 in (bulk - 0.10, bulk, bulk + 0.10):
            for toe2 in (toe - 2.5, toe, toe + 2.5):
                if length2 < 24 or bulk2 < 0.65:
                    continue
                fore = forearm(length2, bulk2, toe2, x_hub, hub_r)
                span2, lo2, hi2, err2 = score_of(arm_y, arm_z, base_y, base_z, fore)
                if err2 < err:
                    err, length, bulk, toe, span, lo, hi = err2, length2, bulk2, toe2, span2, lo2, hi2
    fore = forearm(length, bulk, toe, x_hub, hub_r)
    print(f"CHOOSE L {length:.0f} bulk {bulk:.2f} toe {toe:.1f} S {span:.2f} lean {lo:+.2f}/{hi:+.2f} err {err:.3f}", flush=True)
    return fore, x_hub, length, bulk, toe, span, lo, hi, err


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


def head_radius(ext):
    found = 0.0
    for x in (99.2, 100.4, 101.6, 102.8, 103.6):
        for step in range(24):
            ang = math.pi * 2.0 * step / 24.0
            radius = 1.5
            while radius < 6.0 and inside(ext, V(x, math.cos(ang) * radius, math.sin(ang) * radius)):
                found = max(found, radius)
                radius += 0.12
    return found


def main():
    problems = []
    sun, elbow_p, band = belt_parts()
    arm, inner, outer, ry_floor = build_arm(4.25)
    arm = one_solid(arm, "arm", problems)
    print(
        f"pocket ry floor {ry_floor:.2f}  inner {inner[0][2]:.1f}->{inner[-1][2]:.1f}"
        f"  outer {outer[0][2]:.1f}->{outer[-1][2]:.1f}",
        flush=True,
    )
    problems.extend(skin_problems(arm, band)[0])
    for name, shape in (("sun", sun), ("elbow pulley", elbow_p)):
        hit = overlap(shape, arm)
        print(f"{name} in arm {hit:.2f}", flush=True)
        if hit > 2.0:
            problems.append(f"{name} hits the arm by {hit:.1f}")
    if problems:
        print("NOT SAVED", flush=True)
        for item in problems:
            print(" -", item, flush=True)
        return

    doc = App.openDocument(PATH)
    try:
        finish(doc, arm, sun, elbow_p, band, outer, problems)
    finally:
        App.closeDocument(doc.Name)


def finish(doc, arm, sun, elbow_p, band, outer, problems):
    ext = world(doc.getObject("GSideExtR"))
    tip = Part.makeBox(40, 40, 40, V(HEAD_END, -20, -20))
    ext_b = ext.cut(tip)
    ext_b = one_solid(ext_b, "extension", problems)
    radius = head_radius(ext_b)
    print(f"head radius {radius:.2f}", flush=True)
    if radius + 0.30 > 4.25:
        print("rebuilding arm around a larger bore", flush=True)
        arm, inner, outer, ry_floor = build_arm(radius + 0.35)
        arm = one_solid(arm, "arm", problems)
        problems.extend(skin_problems(arm, band)[0])
        for name, shape in (("sun", sun), ("elbow pulley", elbow_p)):
            hit = overlap(shape, arm)
            if hit > 2.0:
                problems.append(f"{name} hits the arm by {hit:.1f}")

    hit = overlap(arm, ext_b)
    print(f"arm in extension {hit:.2f}", flush=True)
    if hit > 3.0:
        problems.append("upper arm hits the shoulder shaft")
    if not inside(ext_b, V(91.5, 0, 6.0)):
        problems.append("shoulder journal was cut away")
    if inside(ext_b, V(110.0, 0, 0)):
        problems.append("shoulder tip was not cut back")

    shell = world(doc.getObject("ShellRightJ"))
    shell_l = world(doc.getObject("ShellLeftJ"))
    for name, shape, guard in (
        ("right shell", shell, arm),
        ("left shell", shell_l, mirror_x(arm)),
    ):
        hit = overlap(shape, guard)
        print(f"arm in {name} {hit:.2f}", flush=True)
        if hit > 1.0:
            problems.append(f"upper arm hits the {name}")

    frame = doc.getObject("PendulumFrame").Shape
    print(f"frame {frame.Volume:.1f}", flush=True)
    if abs(frame.Volume - 237411) > 2:
        problems.append("pendulum frame changed")
    shields = []
    for name, size in (("GCncShield1", (66.0, 24.0, 9.8)), ("GCncShield2", (66.0, 24.0, 9.8))):
        shape = doc.getObject(name).Shape
        box = shape.BoundBox
        dims = (box.XLength, box.YLength, box.ZLength)
        shields.append([name, round(shape.Volume, 1), round(dims[0], 1), round(dims[1], 1), round(dims[2], 1)])
        print(f"{name} {shape.Volume:.1f} {dims[0]:.1f}x{dims[1]:.1f}x{dims[2]:.1f}", flush=True)
        if abs(shape.Volume - 13659.8) > 0.2 or any(abs(a - b) > 0.2 for a, b in zip(dims, size)):
            problems.append(f"{name} changed size")

    groups_now = {}
    for solid in world(doc.getObject("GElbowR")).Solids:
        groups_now.setdefault(classify(solid), []).append(solid)
        print(f"  old {classify(solid)} vol {solid.Volume:.1f} y {solid.CenterOfMass.y:.1f} z {solid.CenterOfMass.z:.1f}", flush=True)
    for key, count in (("motor", 1), ("motor_pulley", 1), ("shaft_pulley", 1), ("inboard_belt", 2)):
        if len(groups_now.get(key, [])) != count:
            problems.append(f"expected {count} {key}, found {len(groups_now.get(key, []))}")
    if problems:
        print("NOT SAVED", flush=True)
        for item in problems:
            print(" -", item, flush=True)
        return

    motor = groups_now["motor"][0]
    motor_pulley = groups_now["motor_pulley"][0]
    shaft_pulley = groups_now["shaft_pulley"][0]
    in_belt = groups_now["inboard_belt"][0].fuse(groups_now["inboard_belt"][1])
    old_plastic = [s for key, solids in groups_now.items() if key != "motor" for s in solids]
    old_arm = world(doc.getObject("GArmR"))
    old_center, old_vol = com_of(old_arm)
    old_arm_y = old_vol * DENS * old_center.y - OLD_ARM_M * OLD_ARM_Y
    old_arm_z = old_vol * DENS * old_center.z - OLD_ARM_M * OLD_ARM_Z
    old_py, old_pz = plastic_moment(old_plastic)
    old_span, old_lo, old_hi = lean_of(
        2 * MOTOR_KG * Y_M + 2 * old_py + 2 * old_arm_y,
        2 * MOTOR_KG * Z_M + 2 * old_pz + 2 * old_arm_z,
    )
    print(f"CURRENT S {old_span:.2f} lean {old_lo:+.2f}/{old_hi:+.2f}", flush=True)

    center, vol = com_of(arm)
    arm_y = vol * DENS * center.y - OLD_ARM_M * OLD_ARM_Y
    arm_z = vol * DENS * center.z - OLD_ARM_M * OLD_ARM_Z
    print(f"new arm vol {vol:.1f} com y {center.y:.2f} z {center.z:.2f}", flush=True)
    shaft = Part.makeCylinder(1.0, (CX + OUT_W * 0.5 - 0.45) - 58.30, V(58.30, 0, 0), V(1, 0, 0))
    pin = Part.makeCylinder(2.80, 24.0, V(100.0, EY, EZ), V(1, 0, 0))
    base_y, base_z = plastic_moment([motor_pulley, shaft_pulley, in_belt, sun, band, elbow_p, shaft, pin])
    hub_r = min(9.0, outer[-1][2] * 0.66)
    fore, x_hub, length, bulk, toe, span, lo, hi, err = search_forearm(
        arm, arm_y, arm_z, base_y, base_z, hub_r
    )
    pin = Part.makeCylinder(2.80, (x_hub + 8.6) - 100.0, V(100.0, EY, EZ), V(1, 0, 0))
    fore = one_solid(fore, "forearm", problems)
    base_y, base_z = plastic_moment([motor_pulley, shaft_pulley, in_belt, sun, band, elbow_p, shaft, pin])
    span, lo, hi, err = score_of(arm_y, arm_z, base_y, base_z, fore)
    print(f"FINAL S {span:.2f} lean {lo:+.2f}/{hi:+.2f} err {err:.3f}", flush=True)
    gap = overlap(fore, arm)
    pin_arm = overlap(pin, arm)
    pin_fore = overlap(pin, fore)
    print(f"forearm in arm {gap:.2f}  pin in arm {pin_arm:.2f}  pin in forearm {pin_fore:.2f}", flush=True)
    if gap > 2.0:
        problems.append("forearm hits the upper arm")
    if pin_arm > 2.0 or pin_fore > 2.0:
        problems.append("elbow pin hits a limb")
    if overlap(pin, elbow_p) > 2.0:
        problems.append("elbow pin hits the pulley")
    if overlap(shaft, arm) > 2.0 or overlap(shaft, sun) > 2.0:
        problems.append("inner shaft hits the arm or the sun pulley")
    if err > 0.25:
        problems.append(f"balance missed the target by {err:.2f}")
    if not inside(arm, V(CX + INNER_RX + 1.4, 0.0, 0.0)):
        problems.append("shoulder outboard skin is open")

    groups = []

    def take(name, shape, rgb):
        groups.append({"name": name, "faces": len(shape.Faces), "rgb": list(rgb)})
        return shape

    drive = Part.makeCompound([
        take("motor", motor, (230, 110, 15)),
        take("motor pulley", motor_pulley, (45, 45, 48)),
        take("inboard belt", in_belt, (20, 20, 22)),
        take("shaft pulley", shaft_pulley, (45, 45, 48)),
        take("inner shaft", shaft, (190, 196, 202)),
        take("sun pulley", sun, (45, 45, 48)),
        take("elbow belt", band, (20, 20, 22)),
        take("elbow pulley", elbow_p, (210, 40, 40)),
        take("pin", pin, (176, 184, 192)),
        take("forearm", fore, (230, 170, 30)),
    ])
    if len(drive.Faces) != sum(item["faces"] for item in groups):
        problems.append("elbow face count does not match the coloured solids")
    if problems:
        print("NOT SAVED", flush=True)
        for item in problems:
            print(" -", item, flush=True)
        return

    set_world(doc.getObject("GSideExtR"), ext_b)
    set_world(doc.getObject("GSideExtL"), mirror_x(ext_b))
    set_world(doc.getObject("GArmR"), arm)
    set_world(doc.getObject("GArmL"), mirror_x(arm))
    set_world(doc.getObject("GElbowR"), drive)
    set_world(doc.getObject("GElbowL"), mirror_x(drive))
    doc.getObject("GArmR").Label = "Right upper arm, elbow belt enclosed"
    doc.getObject("GArmL").Label = "Left upper arm, elbow belt enclosed"
    doc.getObject("GElbowR").Label = "Right elbow, belt inside the upper arm"
    doc.getObject("GElbowL").Label = "Left elbow, belt inside the upper arm"
    doc.getObject("GSideExtR").Label = "Right hollow shoulder, trimmed for the enclosed pulley"
    doc.getObject("GSideExtL").Label = "Left hollow shoulder, trimmed for the enclosed pulley"

    report = {
        "faces": groups,
        "forearm_length_mm": length,
        "forearm_bulk": round(bulk, 2),
        "forearm_toe_mm": toe,
        "S": round(span, 2),
        "lean": [round(lo, 2), round(hi, 2)],
        "restore_faces": {},
        "shell_volume": round(shell.Volume, 1),
        "shields": shields,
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


main()
