"""Elbow cables through the extension split and the bearing bore.

Restores the shell, both caps and both arm gears from the pre-hole backup.
A spool on the internal motor feeds two thin cables. They enter the side
extension, run through the bearing bore inside the extension, and leave
through the open split in the extension head. The shell, cap and gear are
not cut.
"""
import json
import math
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
BAK = PATH + ".bak-before-arm"
GEOM = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/elbows-cable-nongui.FCStd"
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

# Cable center through the extension wall, inside the 8 mm bearing bore.
Z_WALL = 3.20
X_ENTRY = 86.05
R_CABLE = 0.30
RESTORE = ("ShellRightJ", "ShellLeftJ", "CapR", "CapL", "GArmGearR", "GArmGearL")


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
        raise ValueError("cylinder shorter than 0.05 mm")
    return Part.makeCylinder(r, axis.Length, p0, axis)


def tube(points, radius):
    parts = [cyl(radius, a, b) for a, b in zip(points, points[1:]) if (b - a).Length >= 0.05]
    shape = parts[0]
    for part in parts[1:]:
        shape = shape.fuse(part)
    return shape


def pulley(r_flange, r_core, x0, width, y, z):
    core = Part.makeCylinder(r_core, width - 1.6, V(x0 + 0.8, y, z), V(1, 0, 0))
    flange_a = Part.makeCylinder(r_flange, 0.8, V(x0, y, z), V(1, 0, 0))
    flange_b = Part.makeCylinder(r_flange, 0.8, V(x0 + width - 0.8, y, z), V(1, 0, 0))
    return core.fuse(flange_a).fuse(flange_b)


def mirror_x(shape):
    return shape.mirror(V(0, 0, 0), V(1, 0, 0))


def separated(a, b):
    ba, bb = a.BoundBox, b.BoundBox
    return (ba.XMax < bb.XMin - 0.05 or ba.XMin > bb.XMax + 0.05
            or ba.YMax < bb.YMin - 0.05 or ba.YMin > bb.YMax + 0.05
            or ba.ZMax < bb.ZMin - 0.05 or ba.ZMin > bb.ZMax + 0.05)


def overlap(shape, other):
    if separated(shape, other):
        return 0.0
    return shape.common(other).Volume


def plastic_moment(shapes):
    ey = ez = mass = 0.0
    for shape in shapes:
        center, vol = com_of(shape)
        part = vol * DENS
        mass += part
        ey += part * center.y
        ez += part * center.z
    return mass, ey, ez


def lean_of(add_y, add_z):
    fixed = [F0[0], F0[1] + add_y, F0[2] + add_z]
    span = math.hypot(fixed[1] + A[1], fixed[2] + A[2])

    def lean(deg):
        t = math.radians(deg)
        x = fixed[0] + A[0] * math.cos(t) - A[2] * math.sin(t)
        zz = fixed[2] + A[0] * math.sin(t) + A[2] * math.cos(t)
        return math.degrees(math.atan2(x, math.hypot(fixed[1] + A[1], zz)))

    vals = [lean(-90 + i * 0.5) for i in range(361)]
    return span, min(vals), max(vals)


def cable_points(sign):
    """sign +1 is the +Z wall and the +Y side of the split. -1 is the other cable.

    From the spool the cables step back into the frame window, cross outside the
    gear, and return to the extension inboard of the bearing. The last axial
    point is past the extension tip.
    """
    lift = 0.6 * sign
    return [
        V(63.25, Y_M + 0.4 * sign, Z_M + sign * 2.6),
        V(52.0, Y_M, 6.0 + lift),
        V(52.0, 47.2, 6.0 + lift),
        V(79.0, 47.2, 6.0 + lift),
        V(79.0, 34.0, 6.0 + lift),
        V(X_ENTRY, 34.0, 5.0 + lift),
        V(X_ENTRY, 6.3, sign * Z_WALL),
        V(X_ENTRY, 0.0, sign * Z_WALL),
        V(98.4, 0.0, sign * Z_WALL),
        V(99.3, sign * 0.42, 0.0),
        V(113.0, sign * 0.42, 0.0),
        V(113.2, Y_M - (0.0 if sign > 0 else 6.8), Z_E + (6.8 if sign > 0 else 0.0)),
    ]


def passage(points, radius):
    return tube(points, radius)


def forearm(extra):
    top = -54.2
    length = 48.0 + extra
    neck = Part.makeBox(4.2, 8.0, 7.0, V(111.0, 18.0, top))
    bar = Part.makeBox(5.0, 12.0, length, V(110.7, 16.0, top - length))
    foot = Part.makeBox(8.0, 16.0, 8.0, V(109.6, 14.0, top - length - 8.0))
    return neck.fuse(bar).fuse(foot)


def main():
    doc = App.openDocument(PATH)
    bak = App.openDocument(BAK)
    try:
        build(doc, bak)
    finally:
        App.closeDocument(doc.Name)
        App.closeDocument(bak.Name)


def build(doc, bak):
    problems = []
    restored = {}
    for name in RESTORE:
        current = world(doc.getObject(name))
        previous = world(bak.getObject(name))
        print(f"{name} current {current.Volume:.1f} faces {len(current.Faces)} "
              f"backup {previous.Volume:.1f} faces {len(previous.Faces)}", flush=True)
        if previous.Volume + 1.0 < current.Volume:
            problems.append(f"{name} backup is smaller than the current solid")
        restored[name] = previous

    arm = world(doc.getObject("GArmR"))
    arm_center, arm_vol = com_of(arm)
    arm_mass = arm_vol * DENS
    arm_y = arm_mass * arm_center.y - OLD_ARM_M * OLD_ARM_Y
    arm_z = arm_mass * arm_center.z - OLD_ARM_M * OLD_ARM_Z

    def score(ey, ez):
        add_y = 2 * MOTOR_KG * Y_M + 2 * ey + 2 * arm_y
        add_z = 2 * MOTOR_KG * Z_M + 2 * ez + 2 * arm_z
        span, lo, hi = lean_of(add_y, add_z)
        err = abs(span - 23.32) + abs(lo + 51.70) + abs(hi - 51.70)
        return span, lo, hi, err

    motor = Part.makeBox(34, 42, 42, V(24, Y_M - 21, Z_M - 21))
    motor = motor.fuse(Part.makeCylinder(5, 2.5, V(56.5, Y_M, Z_M), V(1, 0, 0)))
    shaft = Part.makeCylinder(2.5, 3.4, V(56.2, Y_M, Z_M), V(1, 0, 0))
    frame = world(doc.getObject("PendulumFrame"))
    gear = restored["GArmGearR"]
    spool = None
    for flange, x0, width in ((4.2, 59.0, 4.0), (3.8, 59.2, 3.6), (3.4, 59.4, 3.4)):
        trial = pulley(flange, 2.8, x0, width, Y_M, Z_M).fuse(shaft)
        hit_frame = overlap(trial, frame)
        hit_gear = overlap(trial, gear)
        print(f"spool r {flange:.1f} frame {hit_frame:.1f} gear {hit_gear:.1f}", flush=True)
        if hit_frame < 2.0 and hit_gear < 1.0:
            spool = trial
            break
    if spool is None:
        problems.append("spool does not fit in the frame opening")
        spool = pulley(3.4, 2.8, 59.4, 3.4, Y_M, Z_M).fuse(shaft)

    upper = cable_points(1.0)
    lower = cable_points(-1.0)
    cables = tube(upper, R_CABLE).fuse(tube(lower, R_CABLE))
    drum = pulley(9.2, 6.8, 110.4, 4.8, Y_M, Z_E)
    drum = drum.cut(Part.makeCylinder(3.1, 6.0, V(109.8, Y_M, Z_E), V(1, 0, 0)))
    pin = Part.makeCylinder(2.8, 16.0, V(100.0, Y_M, Z_E), V(1, 0, 0))

    base_mass, base_y, base_z = plastic_moment([spool, cables, drum, pin])
    best = None
    for extra in [float(i) for i in range(0, 31, 2)]:
        mass, ey, ez = plastic_moment([forearm(extra)])
        span, lo, hi, err = score(base_y + ey, base_z + ez)
        if best is None or err < best[0]:
            best = (err, extra, span, lo, hi, mass)
        print(f"foot +{extra:4.0f}  S {span:6.2f}  lean {lo:+6.2f} {hi:+6.2f}  err {err:.2f}", flush=True)
    err, extra, span, lo, hi, foot_mass = best
    # Refine within a millimetre of the best even step.
    for extra2 in (extra - 1.0, extra + 1.0):
        if extra2 < 0:
            continue
        mass, ey, ez = plastic_moment([forearm(extra2)])
        span2, lo2, hi2, err2 = score(base_y + ey, base_z + ez)
        if err2 < err:
            err, extra, span, lo, hi, foot_mass = err2, extra2, span2, lo2, hi2, mass
    arm_plastic = forearm(extra)
    print(f"CHOOSE foot +{extra:.0f} mm  S {span:.2f}  lean {lo:+.2f} / {hi:+.2f}", flush=True)

    groups = []

    def take(name, shape, rgb):
        groups.append({"name": name, "faces": len(shape.Faces), "rgb": list(rgb)})
        return shape

    drive = Part.makeCompound([
        take("motor", motor, (230, 110, 15)),
        take("spool", spool, (35, 35, 38)),
        take("cables", cables, (20, 20, 22)),
        take("drum", drum, (210, 40, 40)),
        take("pin", pin, (176, 184, 192)),
        take("forearm", arm_plastic, (230, 170, 30)),
    ])
    if len(drive.Faces) != sum(item["faces"] for item in groups):
        problems.append("elbow face count does not match the coloured solids")

    ext = world(doc.getObject("GSideExtR"))
    ext_l = world(doc.getObject("GSideExtL"))
    # Entry is a short +Y hole just inboard of the bearing, so its radius stays
    # clear of the cap (x<=85.5) and the bearing (x>=86.5). The axial run is
    # inside the bearing bore. The web cut only opens the kernel up to x=103.5.
    entry = passage(upper[6:8], 0.34).fuse(passage(lower[6:8], 0.34))
    axial = passage(upper[7:10], 0.46).fuse(passage(lower[7:10], 0.46))
    web = passage([upper[9], V(103.5, 0.42, 0.0)], 0.40)
    web = web.fuse(passage([lower[9], V(103.5, -0.42, 0.0)], 0.40))
    cutter = entry.fuse(axial).fuse(web)
    print("cutting extension groove", flush=True)
    ext_cut = ext.cut(cutter)
    print(f"extension {ext.Volume:.1f} -> {ext_cut.Volume:.1f} valid {ext_cut.isValid()} "
          f"solids {len(ext_cut.Solids)}", flush=True)
    if (not ext_cut.isValid()) or len(ext_cut.Solids) != 1:
        problems.append("extension groove did not stay one valid solid")

    mirrored = mirror_x(ext)
    same = overlap(mirrored, ext_l)
    print(f"left extension matches mirror {same:.1f} / {ext_l.Volume:.1f}", flush=True)
    if same > 0.95 * ext_l.Volume:
        ext_l_cut = mirror_x(ext_cut)
    else:
        ext_l_cut = ext_l.cut(mirror_x(cutter))
        if (not ext_l_cut.isValid()) or len(ext_l_cut.Solids) != 1:
            problems.append("left extension groove did not stay one valid solid")
    if ext_l_cut.BoundBox.XMax > -70:
        problems.append("mirrored extension is not on the left side")

    blockers = {
        "shell": restored["ShellRightJ"],
        "cap": restored["CapR"],
        "gear": restored["GArmGearR"],
        "bearing": world(doc.getObject("PoleBearingR")),
        "adapter": world(doc.getObject("GPoleAdapterR")),
        "spacer": world(doc.getObject("GOutputSpacerR")),
        "frame": frame,
        "side_motor": world(doc.getObject("SideMotorR")),
        "arm": arm,
    }
    print("intersection checks", flush=True)
    for label, shape, limit, names in (
        ("spool", spool, 2.0, ("frame", "shell", "gear", "cap")),
        ("cables", cables, 0.4, ("shell", "gear", "cap", "bearing", "adapter", "spacer", "frame", "side_motor", "arm")),
        ("drum", drum, 2.0, ("shell", "gear", "cap", "frame", "arm")),
        ("pin", pin, 8.0, ("shell", "gear", "frame")),
        ("forearm", arm_plastic, 2.0, ("shell", "gear", "cap", "frame")),
        ("groove", cutter, 1.0, ("gear", "shell", "cap", "bearing", "adapter", "spacer", "arm")),
        ("cables-in-ext", cables, 3.0, ()),
    ):
        if label == "cables-in-ext":
            vol = overlap(cables, ext_cut)
            print(f"  cables in the cut extension {vol:.2f}", flush=True)
            if vol > 3.0:
                problems.append(f"cables still occupy the extension ({vol:.1f} mm3)")
            continue
        for name in names:
            vol = overlap(shape, blockers[name])
            if vol > limit:
                problems.append(f"{label} hits {name} by {vol:.1f} mm3")
                print(f"  {label} hits {name} {vol:.1f}", flush=True)
            elif vol > 0.2:
                print(f"  {label} touch {name} {vol:.2f}", flush=True)

    # The bearing bore is the 8 mm hole. The cable center at the bearing must sit in it,
    # in the groove, with extension material still outside it so the journal stays round.
    bore = V(90.0, 0.0, Z_WALL)
    if ext_cut.isInside(bore, 0.05, True):
        problems.append("bearing-bore cable is still inside the extension")
    if not ext.isInside(bore, 0.05, True):
        problems.append("cable center was not in the extension to begin with")
    if blockers["bearing"].isInside(bore, 0.05, True):
        problems.append("cable center is in the bearing race")
    if math.hypot(bore.y, bore.z) >= 4.0:
        problems.append("cable at the bearing is outside the bore")
    skin = V(90.0, 0.0, 3.78)
    if not ext_cut.isInside(skin, 0.04, True):
        problems.append("extension journal was opened at the bearing")
    split = V(106.0, 0.42, 0.0)
    if ext_cut.isInside(split, 0.05, True):
        problems.append("cable in the split head is still buried in the extension")
    shaft = V(90.0, 0.0, 0.0)
    if not gear.isInside(shaft, 0.05, True):
        problems.append("gear shaft center is no longer solid")
    if ext_cut.isInside(shaft, 0.05, True):
        problems.append("extension groove cut into the gear-shaft center")

    shields = []
    for name in ("GCncShield1", "GCncShield2"):
        shape = world(doc.getObject(name))
        box = shape.BoundBox
        shields.append((name, shape.Volume, box.XLength, box.YLength, box.ZLength))
        print(f"{name} {shape.Volume:.1f} {box.XLength:.2f}x{box.YLength:.2f}x{box.ZLength:.2f}", flush=True)
        if abs(shape.Volume - 13659.8) > 2 or abs(box.XLength - 66) > 0.05:
            problems.append(f"{name} changed")

    closed = []
    shell_now = world(doc.getObject("ShellRightJ"))
    shell_new = restored["ShellRightJ"]
    for x in range(86, 100, 2):
        point = V(x, 22, 3)
        before = shell_now.isInside(point, 0.2, True)
        after = shell_new.isInside(point, 0.2, True)
        if after and not before:
            closed.append((x, 22, 3))
    print(f"shell points filled again {closed}", flush=True)

    if problems:
        print("NOT SAVED", flush=True)
        for item in problems:
            print(" -", item, flush=True)
        raise SystemExit(1)

    for name, shape in restored.items():
        set_world(doc.getObject(name), shape)
    set_world(doc.getObject("GSideExtR"), ext_cut)
    set_world(doc.getObject("GSideExtL"), ext_l_cut)
    set_world(doc.getObject("GElbowR"), drive)
    set_world(doc.getObject("GElbowL"), mirror_x(drive))
    doc.getObject("GElbowR").Label = "Right elbow cables, through the extension split and the bearing"
    doc.getObject("GElbowL").Label = "Left elbow cables, through the extension split and the bearing"
    for obj in doc.Objects:
        if hasattr(obj, "purgeTouched"):
            obj.purgeTouched()
    if hasattr(doc, "purgeTouched"):
        doc.purgeTouched()

    report = {
        "faces": groups,
        "foot_extra_mm": extra,
        "S": span,
        "lean": [lo, hi],
        "plastic_g": (base_mass + foot_mass) * 1000.0,
        "restore_faces": {name: len(shape.Faces) for name, shape in restored.items()},
        "extension_faces": len(ext_cut.Faces),
        "shell_filled": closed,
        "shields": shields,
    }
    with open(REPORT, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    doc.saveAs(GEOM)
    print("SAVED", GEOM, flush=True)


main()
