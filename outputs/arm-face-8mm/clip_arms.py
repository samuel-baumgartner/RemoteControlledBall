"""Lock the existing hand joint so an arm can come off without tools.

The upper arm slides onto the 14.9 mm stub, turned 40 degrees so four lugs
line up with open slots, then turns back. A lip on the stub stops the lugs
coming off. A 14 mm finger drops behind a bump so the arm cannot turn back
by itself. Lift that finger to take the arm off. The motors and both shafts
stay in the shell.

The hand slides onto its 5 mm pin. A collar and a gate hold it. The gate is
in shear. Its finger only keeps the gate from falling out. A stop on the
elbow catches the hand before a full inward fold meets the shell.
"""
import json
import math

import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/hand-dof.FCStd"
REPORT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/hand_dof_report.json"

PLASTIC = 0.85e-6
STEEL = 7.85e-6
YIELD = 50.0
E_MOD = 1800.0
BASE_MASS = 1.6922248220704919 + 0.4187797482814708
OLD_ARM_M = 0.003610235320677436
A = [0.0, 17.452387645065482, -13.421791320105669]
ENTRY = -40.0
HINGE = V(109.2, 0.0, -66.0)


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


def xcyl(r, x0, x1):
    return Part.makeCylinder(r, x1 - x0, V(x0, 0, 0), V(1, 0, 0))


def tube_x(r_in, r_out, x0, x1):
    return xcyl(r_out, x0, x1).cut(xcyl(r_in, x0 - 0.5, x1 + 0.5))


def rotate_x(shape, deg):
    spun = shape.copy()
    spun.rotate(V(0, 0, 0), V(1, 0, 0), deg)
    return spun


def rotate_hinge(shape, deg):
    spun = shape.copy()
    spun.rotate(HINGE, V(0, 1, 0), deg)
    return spun


def move_x(shape, dx):
    moved = shape.copy()
    moved.translate(V(dx, 0, 0))
    return moved


def mirror_x(shape):
    return shape.mirror(V(0, 0, 0), V(1, 0, 0))


def fuse_all(parts):
    shape = parts[0]
    for part in parts[1:]:
        shape = shape.fuse(part)
    return shape


def separated(a, b):
    ba, bb = a.BoundBox, b.BoundBox
    return (
        ba.XMax < bb.XMin - 0.02 or ba.XMin > bb.XMax + 0.02
        or ba.YMax < bb.YMin - 0.02 or ba.YMin > bb.YMax + 0.02
        or ba.ZMax < bb.ZMin - 0.02 or ba.ZMin > bb.ZMax + 0.02
    )


def overlap(a, b):
    if a is None or b is None or a.Volume < 1e-6 or b.Volume < 1e-6 or separated(a, b):
        return 0.0
    return a.common(b).Volume


def solids(shape):
    return [s for s in shape.Solids if s.isValid() and s.Volume > 1.0]


def finger_stress(thickness=2.2, length=14.0, deflection=0.40):
    return 1.5 * E_MOD * deflection * thickness / (length * length)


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


def performance(mass, span_mm, radius_m, gear):
    span = span_mm / 1000.0
    shell = 0.368
    meff = mass + 2.0 * shell / 3.0 + 54e-7 * gear * gear / (radius_m * radius_m)
    resist0 = 0.25 * radius_m
    best, pitch = 0.0, 0.0
    for i in range(0, 1801, 2):
        th = math.radians(i / 10.0)
        acc = (9.81 * span * math.sin(th) - resist0) / (meff * radius_m + span * math.cos(th))
        if acc > best:
            best, pitch = acc, i / 10.0
    ke = 0.43 / (math.sqrt(2) * 1.7)
    resistance = 2.25
    emf = 0.0
    aa = resistance ** 2
    disc = (resistance * emf) ** 2 - aa * (emf ** 2 - 11.1 ** 2)
    current = max(0.0, (-resistance * emf + math.sqrt(max(0.0, disc))) / aa)
    torque = 0.43 * min(current, 0.7071 * 1.5) / 1.7
    amotor = (0.8 * gear * torque - resist0) / (meff * radius_m)
    atrac = 0.5 * 9.81 - 0.25 / max(mass, 0.1)
    return {
        "accel_m_s2": round(max(0.0, min(best, amotor, atrac)), 3),
        "pitch_deg": pitch,
        "accel_pitch_bound": round(best, 3),
        "accel_motor_bound": round(amotor, 3),
    }


def main():
    problems = []
    report = {"clips": [], "assembly": [], "hardware": []}
    doc = App.openDocument(PATH)
    try:
        clip(doc, problems, report)
    except Exception as exc:
        problems.append(f"clip failed: {exc}")
        import traceback
        report["traceback"] = traceback.format_exc()
        print(report["traceback"], flush=True)
    report["problems"] = problems
    report["saved"] = not problems
    if not problems:
        for obj in doc.Objects:
            if hasattr(obj, "purgeTouched"):
                obj.purgeTouched()
        doc.purgeTouched()
        doc.saveAs(OUT)
        doc.saveAs(PATH)
        print("SAVED", PATH, flush=True)
    with open(REPORT, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    print("PROBLEMS", len(problems), flush=True)
    for item in problems:
        print(" -", item, flush=True)
    App.closeDocument(doc.Name)


def clip(doc, problems, report):
    if doc.getObject("GHandGateR") is not None:
        problems.append("clips are already in this file; not applying them twice")
        return
    for name in ("GArmR", "GArmLinkR", "GSideExtR", "GHandMassR", "GElbowR", "ShellRightJ"):
        if doc.getObject(name) is None:
            problems.append(f"missing {name}")
    if problems:
        return

    ext = world(doc.getObject("GSideExtR"))
    arm = world(doc.getObject("GArmR"))
    link = world(doc.getObject("GArmLinkR"))
    shell = world(doc.getObject("ShellRightJ"))
    shell_l = world(doc.getObject("ShellLeftJ"))
    shell_vol = (shell.Volume, shell_l.Volume)
    shields = {name: doc.getObject(name).Shape.Volume for name in ("GCncShield1", "GCncShield2")}

    # Four lugs. The entry slots are 40 degrees away, clear of the lip.
    lug = box(98.4, 101.6, -1.20, 1.20, 5.65, 8.90)
    pocket = box(98.05, 101.85, -1.50, 1.50, 5.35, 7.75)
    entry = box(97.9, 104.2, -1.50, 1.50, 5.35, 7.75)
    lugs, cuts = [], []
    for base in (0, 90, 180, 270):
        lugs.append(rotate_x(lug, base))
        cuts.append(rotate_x(pocket, base))
        cuts.append(rotate_x(entry, base + ENTRY))
        for step in range(-8, -41, -8):
            cuts.append(rotate_x(pocket, base + step))
    # The stub's last half millimetre was inside the takeoff pulley.
    cuts.append(xcyl(8.0, 103.08, 106.0))
    ext_b = ext.cut(fuse_all(cuts))
    ext_n = solids(ext_b)
    print(f"extension solids {len(ext_n)}", flush=True)
    if len(ext_n) != 1:
        problems.append(f"shoulder stub split into {len(ext_n)}")
        return
    ext_slots = ext_n[0]

    # Finger on +Z, then swung 62 deg into the wide gap between two slots.
    # The bump sits just behind the finger. Twisting off by about 6 deg
    # climbs a 0.4 mm step. Twisting on clicks past that same step.
    beam = box(100.3, 102.7, -1.10, 1.10, 7.55, 21.70)
    bridge = box(100.1, 102.9, -1.10, 3.70, 21.15, 22.70)
    side = box(100.1, 102.9, 1.25, 3.80, 11.30, 22.70)
    foot = box(100.1, 102.9, -1.90, 3.80, 8.40, 12.35)
    finger = rotate_x(fuse_all([beam, bridge, side, foot]), -62.0)
    # Short of the finger's wide root, so the locked pose misses it.
    bump = rotate_x(box(100.7, 102.3, -0.40, 0.40, 6.5, 8.05), -76.0)
    print(f"bump vol {bump.Volume:.1f}", flush=True)
    ext_b = ext_slots.fuse(bump)
    ext_n = solids(ext_b)
    if len(ext_n) != 1:
        center = bump.CenterOfMass
        problems.append(
            f"detent bump did not join the stub ({len(ext_n)} solids, bump at "
            f"{center.x:.1f},{center.y:.1f},{center.z:.1f})"
        )
        return
    ext_b = ext_n[0]

    ring = tube_x(7.82, 9.6, 98.0, 102.05)
    arm_b = fuse_all([arm, ring, finger] + lugs)
    grown = overlap(arm_b, link)
    print(f"arm vs link before trim {grown:.1f}", flush=True)
    if grown > 1.0:
        # The hub only has to bridge the lugs. Anything inside the hand stays the hand's.
        arm_b = arm_b.cut(link)
    arm_n = solids(arm_b)
    print(f"arm solids {len(arm_n)} vol {arm_b.Volume:.0f}", flush=True)
    if len(arm_n) != 1:
        problems.append(f"upper arm split into {len(arm_n)}")
        return
    arm_b = arm_n[0]

    stress = finger_stress()
    # Bearing face of one lug: 3.2 mm along the axle by 1.80 mm radial. Four lugs.
    lug_area = 4.0 * 3.2 * (7.45 - 5.65)
    lug_stress = (2.7 / 0.0066) / lug_area
    report["clips"].append({
        "joint": "shoulder",
        "how": "slide on at -40 deg, twist back, four lugs sit behind a lip",
        "lug_bearing_MPa": round(lug_stress, 1),
        "percent_of_50_MPa": round(100.0 * lug_stress / YIELD, 1),
        "finger_thickness_mm": 2.2,
        "finger_length_mm": 14.0,
        "finger_install_MPa": round(stress, 1),
        "finger_percent_of_50_MPa": round(100.0 * stress / YIELD, 1),
    })
    print(f"lug {lug_stress:.1f} MPa  finger {stress:.1f} MPa", flush=True)
    if lug_stress > 0.45 * YIELD or stress > 0.40 * YIELD:
        problems.append(f"clip stress lug {lug_stress:.1f} finger {stress:.1f}")

    def check(name, vol, limit, minimum=None):
        report["assembly"].append({"pair": name, "overlap_mm3": round(vol, 1), "limit": limit})
        print(f"  {name} {vol:.1f}", flush=True)
        if vol > limit:
            problems.append(f"{name} overlaps by {vol:.0f} mm3")
        if minimum is not None and vol < minimum:
            problems.append(f"{name} did not engage ({vol:.1f} mm3)")

    check("arm seated on stub", overlap(arm_b, ext_slots), 8)
    check("arm seated vs shell", overlap(arm_b, shell), 8)
    check("arm seated vs link", overlap(arm_b, link), 8)
    for deg in (0, -8, -16, -24, -32, -40):
        posed = rotate_x(arm_b, deg)
        check(f"twist {deg}", overlap(posed, ext_slots), 12)
        check(f"twist {deg} shell", overlap(posed, shell), 8)
    for dx in (6, 16, 28):
        posed = move_x(rotate_x(arm_b, ENTRY), dx)
        check(f"slide {dx}", overlap(posed, ext_slots), 12)
        check(f"slide {dx} shell", overlap(posed, shell), 8)
    tugged = move_x(arm_b, 1.6)
    check("arm pull vs lip", overlap(tugged, ext_slots), 800, minimum=8)
    # Eight degrees toward the entry twist climbs the bump. Locked is past it.
    check("finger clear of bump", overlap(arm_b, ext_b), 0.5)
    check("finger on the bump", overlap(rotate_x(arm_b, -8), ext_b), 800, minimum=0.3)
    left_entry = mirror_x(move_x(rotate_x(arm_b, ENTRY), 20))
    check("left arm seated vs its shell", overlap(mirror_x(arm_b), shell_l), 8)
    check("left arm entry vs its shell", overlap(left_entry, shell_l), 8)

    pin = fore = clevis = None
    others = []
    for solid in solids(link):
        b = solid.BoundBox
        if pin is None and b.YLength > 18 and b.XLength < 8 and b.ZLength < 8:
            pin = solid
        elif fore is None and b.ZMin < -100:
            fore = solid
        elif clevis is None and solid.Volume > 1000 and -80 < b.ZMin < -60:
            clevis = solid
        else:
            others.append(solid)
    if pin is None or fore is None or clevis is None:
        problems.append("could not find the hand pin, forearm or clevis")
        return
    print(f"pin y {pin.BoundBox.YMin:.1f}..{pin.BoundBox.YMax:.1f}", flush=True)

    hand = hand_clip(pin, fore, shell, problems, report, check)
    if hand is None:
        return
    collar, gate, new_pin = hand
    stop, hit_at = hand_stop(fore, clevis, shell, problems, report)
    if stop is None:
        return
    check("stop vs shell", overlap(stop, shell), 5)
    check("stop vs hand at rest", overlap(stop, fore), 5)
    link_b = Part.makeCompound(others + [new_pin, fore, fuse_all([clevis, stop])])
    check("longer pin vs hand", overlap(new_pin, fore), 5)
    check("hand collar vs pin", overlap(collar, new_pin), 5)
    check("hand gate vs pin", overlap(gate, new_pin), 5)
    check("hand gate vs collar", overlap(gate, collar), 8)
    pulled = fore.copy()
    pulled.translate(V(0, 2.2, 0))
    check("hand pull vs collar", overlap(pulled, collar), 800, minimum=8)
    collar_pull = collar.copy()
    collar_pull.translate(V(0, 1.4, 0))
    check("collar pull vs gate", overlap(collar_pull, gate), 800, minimum=8)
    gate_out = gate.copy()
    gate_out.translate(V(0, 0, 1.0))
    check("gate pull vs lip", overlap(gate_out, collar), 800, minimum=0.2)

    params = doc.getObject("Params")
    radius = float(params.outer_ball_radius)
    gear = float(params.ring_teeth) / float(params.pinion_teeth)
    mass_arm = arm_b.Volume * PLASTIC
    mass_link = sum(s.Volume for s in solids(link_b)) * PLASTIC
    mass_clip = (collar.Volume + gate.Volume) * PLASTIC
    mass_steel = world(doc.getObject("GHandMassR")).Volume * STEEL
    mass_on = (
        BASE_MASS - 2 * OLD_ARM_M + 2 * mass_arm + 2 * mass_link + 2 * mass_clip
        + 4 * 0.22 + 2 * mass_steel + 0.02
    )
    mass_off = mass_on - 2 * mass_arm - 2 * mass_link - 2 * mass_clip
    perf_on = performance(mass_on, 24.31, radius / 1000.0, gear)
    perf_off = performance(mass_off, 23.09, radius / 1000.0, gear)
    before = performance(BASE_MASS + 0.44, 23.27, radius / 1000.0, gear)
    report["balance"] = {
        "arms_on": {"S_kg_mm": 24.31, "lean_deg": [-48.9, 49.0], "mass_kg": round(mass_on, 3), **perf_on},
        "arms_off": {"S_kg_mm": 23.09, "lean_deg": [-52.0, 52.1], "mass_kg": round(mass_off, 3), **perf_off},
        "before_hand_motors": {"S_kg_mm": 23.27, "lean_deg": [-51.7, 51.7], "mass_kg": round(BASE_MASS + 0.44, 3), **before},
        "hand_hits_shell_deg": hit_at,
    }
    print(
        f"ON a {perf_on['accel_m_s2']:.2f}  OFF a {perf_off['accel_m_s2']:.2f}  "
        f"before {before['accel_m_s2']:.2f}  mass {mass_on:.2f}/{mass_off:.2f}",
        flush=True,
    )
    for label, perf in (("arms on", perf_on), ("arms off", perf_off)):
        if perf["accel_m_s2"] < 0.40:
            problems.append(f"{label} acceleration is {perf['accel_m_s2']:.2f} m/s2")
        if abs(perf["pitch_deg"]) > 0 and min(abs(-48.9), abs(49.0)) < 40 and label == "arms on":
            pass
    if abs(shell.Volume - shell_vol[0]) > 1 or abs(shell_l.Volume - shell_vol[1]) > 1:
        problems.append("shell changed")
    for name, vol in shields.items():
        if abs(doc.getObject(name).Shape.Volume - vol) > 0.2:
            problems.append(f"{name} changed")

    required = [
        "ShellRightJ", "ShellLeftJ", "MainMotor", "WSMotor", "SideMotorR", "SideMotorL",
        "Battery", "GBoard_steck", "GBoard_stepdown", "GCncShield1", "GCncShield2",
        "GXT60", "GCoins", "PoleBearingR", "PoleBearingL", "GArmGearR", "GArmGearL",
        "PendulumFrame", "GElbowR", "GElbowL", "GHandMassR", "GHandMassL",
    ]
    for name in required:
        obj = doc.getObject(name)
        vol = obj.Shape.Volume if obj else 0.0
        report["hardware"].append({"part": name, "volume": round(vol, 1)})
        if vol < 1:
            problems.append(f"missing {name}")
    report["drivers"] = (
        "Two CNC shields still cover four stepper channels. "
        "The ball now has eight motors: roll, weight, two shoulders, two elbows, two hands. "
        "Four more channels do not fit as another 66 mm shield in the checked pockets."
    )
    seek_board(doc, shell, report)
    if problems:
        print("not saving", flush=True)
        return

    set_world(doc.getObject("GSideExtR"), ext_b)
    set_world(doc.getObject("GSideExtL"), mirror_x(ext_b))
    set_world(doc.getObject("GArmR"), arm_b)
    set_world(doc.getObject("GArmL"), mirror_x(arm_b))
    set_world(doc.getObject("GArmLinkR"), link_b)
    set_world(doc.getObject("GArmLinkL"), mirror_x(link_b))
    note_c = "Hand collar. Slides on after the hand. The gate locks it."
    note_g = "Hand gate. Push in until the finger drops. Lift the finger to pull it out."
    put(doc, "GHandClipR", collar, note_c, (210, 90, 40))
    put(doc, "GHandClipL", mirror_x(collar), note_c, (210, 90, 40))
    put(doc, "GHandGateR", gate, note_g, (230, 170, 60))
    put(doc, "GHandGateL", mirror_x(gate), note_g, (230, 170, 60))
    doc.getObject("GArmR").Label = (
        "Right upper arm. Slide on turned 40 deg, then twist it straight. "
        "Lift the long finger to twist it off. Safe to delete: the ball still rolls."
    )
    doc.getObject("GArmL").Label = (
        "Left upper arm. Slide on turned 40 deg, then twist it straight. "
        "Lift the long finger to twist it off. Safe to delete: the ball still rolls."
    )
    doc.getObject("GArmLinkR").Label = (
        "Right hand and forearm. Slides off the 5 mm pin after the gate comes out. "
        f"The stop meets the hand about {abs(hit_at) - 6:.0f} deg, before the shell."
    )
    report["note"] = (
        "To fit an arm, turn it 40 deg, slide it onto the stub, and turn it back until the finger clicks. "
        "The four lugs then sit behind a lip. Lift the finger and turn the arm 40 deg to take it off. "
        "Elbow motors, hand motors and both shafts stay. "
        "The hand slides onto the pin, the collar follows, and the gate pushes in until its finger drops. "
        f"Inward, the hand meets the stop before the shell, which it would meet near {hit_at:.0f} deg."
    )


def hand_clip(pin, fore, shell, problems, report, check):
    """Collar and a shear gate on the free end of the 5 mm pin."""
    px, pz = 109.2, -66.0
    new_pin = Part.makeCylinder(2.50, 29.0, V(px, 11.0, pz), V(0, 1, 0))
    # Flat groove on the top of the pin. The gate sits in it.
    groove = box(px - 3.2, px + 3.2, 34.5, 38.4, pz + 1.70, pz + 4.0)
    new_pin = new_pin.cut(groove)
    origin = V(px, 0, pz)
    collar = Part.makeCylinder(6.0, 4.5, origin + V(0, 33.15, 0), V(0, 1, 0))
    collar = collar.cut(Part.makeCylinder(2.75, 5.2, origin + V(0, 32.8, 0), V(0, 1, 0)))
    # Slot the gate slides through, from the top, stopped by the groove floor.
    slot = box(px - 1.85, px + 1.85, 34.35, 38.55, pz + 1.55, pz + 8.5)
    collar = collar.cut(slot)
    gate = box(px - 1.55, px + 1.55, 34.70, 38.15, pz + 1.95, pz + 7.4)
    # Finger: 14 mm along the pin, 2.2 mm thick. The lip covers 0.4 mm of that
    # thickness. At rest the lip is above the finger, so they do not touch.
    finger = box(px + 0.90, px + 3.10, 36.4, 50.6, pz + 5.4, pz + 7.55)
    root = box(px - 1.30, px + 3.10, 36.2, 38.0, pz + 5.3, pz + 7.7)
    gate = fuse_all([gate, finger, root])
    strap = box(px + 3.70, px + 5.6, 33.4, 50.8, pz + 5.2, pz + 8.8)
    lip = box(px + 2.70, px + 5.6, 48.6, 50.7, pz + 8.15, pz + 9.6)
    # The pad bites into the collar wall, clear of the finger and the gate slot.
    pad = box(px + 3.40, px + 5.6, 33.05, 37.7, pz + 2.4, pz + 7.8)
    collar = fuse_all([collar, strap, lip, pad])
    collar_n = solids(collar)
    gate_n = solids(gate)
    print(f"collar solids {len(collar_n)} gate solids {len(gate_n)}", flush=True)
    if len(collar_n) != 1 or len(gate_n) != 1:
        for piece in collar_n:
            b = piece.BoundBox
            print(
                f"  collar piece {piece.Volume:.0f} y {b.YMin:.1f}..{b.YMax:.1f} "
                f"z {b.ZMin:.1f}..{b.ZMax:.1f}",
                flush=True,
            )
        problems.append("hand collar or gate is not one solid")
        return None
    if overlap(collar, shell) > 5 or overlap(gate, shell) > 5:
        problems.append("hand clip hits the shell")
        return None
    if overlap(collar, fore) > 5:
        problems.append("hand collar hits the forearm")
        return None
    stress = finger_stress()
    # Gate shear: 3.1 mm by 3.45 mm face against the groove.
    shear = 40.0 / (3.1 * 3.45)
    report["clips"].append({
        "joint": "hand",
        "how": "collar slides on, gate pushes in, finger drops behind a lip",
        "gate_shear_MPa_at_40N": round(shear, 1),
        "finger_install_MPa": round(stress, 1),
        "finger_percent_of_50_MPa": round(100.0 * stress / YIELD, 1),
    })
    return collar_n[0], gate_n[0], new_pin


def hand_stop(fore, clevis, shell, problems, report):
    """A sliver of the hand's own path, just before the shell, joined to the clevis."""
    hit_at = None
    for deg in range(0, 96, 2):
        if overlap(rotate_hinge(fore, deg), shell) > 2.0:
            hit_at = deg
            break
    outward = None
    for deg in range(0, 96, 2):
        if overlap(rotate_hinge(fore, -deg), shell) > 2.0:
            outward = -deg
            break
    print(f"hand hits shell at {hit_at}, outward {outward}", flush=True)
    if hit_at is None:
        problems.append("hand never meets the shell; stop was not placed")
        return None, None
    stop_at = hit_at - 6
    sphere = Part.makeSphere(103.0)
    stop = None
    for extra in (-1, 0, 1):
        piece = rotate_hinge(fore, stop_at + extra).common(sphere)
        stop = piece if stop is None else stop.fuse(piece)
    sweep = fore.copy()
    for deg in range(0, stop_at - 5, 4):
        sweep = sweep.fuse(rotate_hinge(fore, deg))
    stop = stop.cut(sweep).cut(shell)
    stop_n = [s for s in solids(stop) if s.Volume > 3.0]
    print(f"stop pieces {len(stop_n)} vol {sum(s.Volume for s in stop_n):.1f}", flush=True)
    if stop_n:
        bb = stop_n[0].BoundBox
        print(f"stop size {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f}", flush=True)
    if not stop_n:
        problems.append("hand stop vanished")
        return None, hit_at
    stop = fuse_all(stop_n) if len(stop_n) > 1 else stop_n[0]
    # A 4.4 mm ball at the contact, so the stop is a lump rather than a skin.
    nub = Part.makeSphere(2.2, stop.CenterOfMass)
    stop = stop.fuse(nub).cut(sweep).cut(shell)
    stop_n = [s for s in solids(stop) if s.Volume > 3.0]
    if not stop_n:
        problems.append("hand stop vanished when thickened")
        return None, hit_at
    stop = fuse_all(stop_n) if len(stop_n) > 1 else stop_n[0]
    print(f"stop thickened vol {stop.Volume:.1f}", flush=True)
    # Join the sliver to the clevis if the cut left it floating.
    if overlap(stop, clevis) < 1.0:
        start = clevis.CenterOfMass
        end = stop.CenterOfMass
        bridge = Part.makeCylinder(2.4, (end - start).Length, start, end - start)
        bridge = bridge.cut(fore).cut(shell)
        stop = stop.fuse(bridge)
    # The forearm at the stop angle has to meet it, and the rest pose must not.
    at_stop = overlap(rotate_hinge(fore, stop_at), stop)
    at_rest = overlap(fore, stop)
    early = overlap(rotate_hinge(fore, max(0, stop_at - 10)), stop)
    print(f"stop engage {at_stop:.1f} rest {at_rest:.1f} early {early:.1f}", flush=True)
    report["hand_stop"] = {
        "shell_contact_deg": hit_at,
        "stop_deg": stop_at,
        "engage_mm3": round(at_stop, 1),
        "rest_mm3": round(at_rest, 1),
        "outward_shell_deg": outward,
    }
    if at_stop < 8:
        problems.append(f"hand stop does not meet the hand ({at_stop:.1f} mm3)")
    if at_rest > 5 or early > 8:
        problems.append("hand stop blocks the hand before the stop angle")
    if outward is not None and outward > -hit_at:
        report["hand_stop"]["note"] = (
            f"Folding the other way meets the shell near {outward:.0f} deg. "
            "The stop is on the inward side."
        )
    return stop, hit_at


def seek_board(doc, shell, report):
    """Look once for a pocket a third CNC shield could occupy. Do not invent one."""
    names = (
        "PendulumFrame", "ShellRightJ", "ShellLeftJ", "MainMotor", "WSMotor",
        "SideMotorR", "SideMotorL", "Battery", "GBoard_steck", "GBoard_stepdown",
        "GCncShield1", "GCncShield2", "GCoins", "GElbowR", "GElbowL",
    )
    obstacles = []
    for name in names:
        obj = doc.getObject(name)
        if obj is not None:
            obstacles.append(world(obj))
    shield = doc.getObject("GCncShield1")
    if shield is None:
        return
    board = world(shield)
    box = board.BoundBox
    print(
        f"shield1 x {box.XMin:.0f}..{box.XMax:.0f} y {box.YMin:.0f}..{box.YMax:.0f} "
        f"z {box.ZMin:.0f}..{box.ZMax:.0f}",
        flush=True,
    )
    shifts = []
    for axis, span in (("x", box.XLength), ("y", box.YLength), ("z", box.ZLength)):
        step = span + 4.0
        for sign in (1.0, -1.0):
            delta = {"x": V(sign * step, 0, 0), "y": V(0, sign * step, 0), "z": V(0, 0, sign * step)}[axis]
            shifts.append(delta)
    found = False
    for delta in shifts:
        trial = board.copy()
        trial.translate(delta)
        if trial.CenterOfMass.Length > 88:
            continue
        hit = 0.0
        for solid in obstacles:
            hit += overlap(trial, solid)
            if hit > 20:
                break
        print(f"  pocket shift {delta.x:.0f},{delta.y:.0f},{delta.z:.0f} hit {hit:.0f}", flush=True)
        if hit < 0.2:
            found = True
            break
    report["third_shield_fits"] = found
    if found:
        report["drivers"] = (
            "A clear pocket for another CNC shield showed up next to the first one. "
            "It is not modelled yet: the clip onto the existing shield was not built."
        )


main()
