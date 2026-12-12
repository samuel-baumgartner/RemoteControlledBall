"""Retain the four pendulum motors and prove each one can still be installed.

Side motors drop in through the open top, then the lid caps the hatch and the
shaft end. The weight-shift motor slides in from the rear onto a new floor;
a roof lip is held up while it goes in. The main motor slides in along its
tilted mouth; a tongue is held aside, and new walls close the open faces.
"""
import math
import os
import traceback

import FreeCAD as App
import Part

V = App.Vector
# The live file already has the thin retainers fused in. Build on the model
# from before those retainers, so a second run does not stack a second set.
PATH = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/elbow_dof.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
REPORT = os.path.join(OUT, "retainers.txt")
LINES = []
FAILS = []


def say(text):
    LINES.append(text)
    print(text, flush=True)


def fail(text):
    FAILS.append(text)
    say("FAIL " + text)


def shown(obj):
    placed = obj.getGlobalPlacement()
    raw = obj.Shape.copy()
    raw.Placement = App.Placement()
    # An identity transform still rebuilds every curve, and a saved BSpline can
    # have knots too close for that rebuild. Skip it when the part is already
    # in world coordinates.
    if placed.Base.Length < 1e-7 and placed.Rotation.Angle < 1e-7:
        return raw
    try:
        return raw.transformGeometry(placed.toMatrix())
    except Exception:
        located = obj.Shape.copy()
        located.Placement = placed
        return located


def box(xa, xb, ya, yb, za, zb):
    xa, xb = (xa, xb) if xa <= xb else (xb, xa)
    ya, yb = (ya, yb) if ya <= yb else (yb, ya)
    za, zb = (za, zb) if za <= zb else (zb, za)
    return Part.makeBox(max(xb - xa, 0.05), max(yb - ya, 0.05), max(zb - za, 0.05), V(xa, ya, za))


def overlap(a, b):
    if a is None or b is None or a.Volume < 1 or b.Volume < 1:
        return 0.0
    ba, bb = a.BoundBox, b.BoundBox
    if ba.XMax < bb.XMin or ba.XMin > bb.XMax or ba.YMax < bb.YMin or ba.YMin > bb.YMax or ba.ZMax < bb.ZMin or ba.ZMin > bb.ZMax:
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def bb(shape):
    b = shape.BoundBox
    return (
        f"x {b.XMin:.1f}..{b.XMax:.1f} y {b.YMin:.1f}..{b.YMax:.1f} "
        f"z {b.ZMin:.1f}..{b.ZMax:.1f} vol {shape.Volume:.0f} solids {len(shape.Solids)}"
    )


def unit(vector):
    out = V(vector)
    out.normalize()
    return out


def slab(center, normal, along, half_u, half_v, gap, thick):
    normal = unit(normal)
    along = unit(along)
    other = unit(normal.cross(along))
    origin = center + normal * gap
    corners = [
        origin - along * half_u - other * half_v,
        origin + along * half_u - other * half_v,
        origin + along * half_u + other * half_v,
        origin - along * half_u + other * half_v,
    ]
    face = Part.Face(Part.makePolygon(corners + [corners[0]]))
    solid = face.extrude(normal * thick)
    if solid.Volume < 1:
        raise RuntimeError(f"slab {solid.Volume}")
    return solid


def clip_bar(origin, normal, gdir, width, g_tip, g_root, gap, thick):
    """Broad strap. Rounded nose at g_tip, square root at g_root, `thick` along normal."""
    normal = unit(normal)
    gdir = unit(gdir)
    across = normal.cross(gdir)
    radius = thick * 0.5
    tip = origin + gdir * (g_tip + radius) + normal * (gap + radius)
    root = origin + gdir * g_root + normal * (gap + radius)
    points = []
    for step in range(9):
        angle = math.pi * step / 8.0
        points.append(tip - gdir * (radius * math.sin(angle)) + normal * (radius * math.cos(angle)))
    points.extend((root - normal * radius, root + normal * radius, points[0]))
    face = Part.Face(Part.makePolygon(points))
    solid = face.extrude(across * width)
    solid.translate(-across * (width * 0.5))
    if solid.Volume < 1:
        raise RuntimeError(f"clip bar {solid.Volume}")
    return solid


def fuse_all(parts):
    shape = parts[0]
    for part in parts[1:]:
        shape = shape.fuse(part)
    return shape


def one_solid(shape, name, minimum):
    if (not shape.isValid()) or len(shape.Solids) != 1 or shape.Volume < minimum:
        fail(f"{name} invalid solids {len(shape.Solids)} vol {shape.Volume:.0f}")
        return False
    say(f"{name} {bb(shape)}")
    return True


def clip(shape, seed, pad):
    b = seed.BoundBox
    return shape.common(box(b.XMin - pad, b.XMax + pad, b.YMin - pad, b.YMax + pad, b.ZMin - pad, b.ZMax + pad))


def path(motor, direction, distances, obstacle):
    vals = []
    worst = 0.0
    for dist in distances:
        moved = motor.copy()
        moved.translate(unit(direction) * dist)
        hit = overlap(moved, obstacle)
        vals.append(f"{dist:.0f}:{hit:.0f}")
        worst = max(worst, hit)
    return worst, " ".join(vals)


def must_clear(name, shape, obstacles):
    for obs_name, obs in obstacles:
        hit = overlap(shape, obs)
        if hit > 5:
            fail(f"{name} hits {obs_name} {hit:.0f}")
        elif hit > 0.5:
            say(f"  {name} grazes {obs_name} {hit:.1f}")


def main():
    for name in ("retain_frame.brep", "retain_case.brep", "retain_lid_r.brep", "retain_lid_l.brep"):
        path = os.path.join(OUT, name)
        if os.path.exists(path):
            os.remove(path)
    doc = App.openDocument(PATH)
    frame = shown(doc.getObject("PendulumFrame"))
    case = shown(doc.getObject("BatteryCase"))
    lid_r = shown(doc.getObject("GArmLidR"))
    lid_l = shown(doc.getObject("GArmLidL"))
    motors = {name: shown(doc.getObject(name)) for name in ("MainMotor", "WSMotor", "SideMotorR", "SideMotorL")}
    say("loaded frame " + bb(frame))
    say("loaded case " + bb(case))

    obstacles = []
    for name in (
        "ShellRightJ", "ShellLeftJ", "GCncShield1", "GCncShield2", "Battery",
        "GCoins", "GCoinRetainerL", "GCoinRetainerR", "GArmR", "GArmL",
        "GArmLinkR", "GArmLinkL", "GBallRingR", "GBallRingL", "MainGear",
        "GArmPinionR", "GArmPinionL", "GArmGearR", "GArmGearL", "WSGearBody",
        "GXT60", "GBoard_steck", "GBoard_stepdown",
    ):
        obj = doc.getObject(name)
        if obj is not None and hasattr(obj, "Shape") and obj.Shape.Volume > 1:
            obstacles.append((name, shown(obj)))

    hubs = []
    for name in ("GWSHub", "GWSBore", "GArmPlateR"):
        obj = doc.getObject(name)
        if obj is not None and hasattr(obj, "Shape"):
            shape = shown(obj)
            hubs.append(name)
            say(f"{name} {bb(shape)}")
    side_ok = build_side(frame, lid_r, lid_l, motors, obstacles)
    ws_ok = build_ws(frame, case, motors["WSMotor"], obstacles)
    main_ok = build_main(side_ok[2] if side_ok else frame, motors["MainMotor"], obstacles)
    if FAILS or not (side_ok and ws_ok and main_ok):
        say("no breps written")
        return
    lid_r_new, lid_l_new, _side_frame = side_ok
    case_new = ws_ok
    frame_new = main_ok
    frame_new.exportBrep(os.path.join(OUT, "retain_frame.brep"))
    case_new.exportBrep(os.path.join(OUT, "retain_case.brep"))
    lid_r_new.exportBrep(os.path.join(OUT, "retain_lid_r.brep"))
    lid_l_new.exportBrep(os.path.join(OUT, "retain_lid_l.brep"))
    say("exported retainers")


def build_side(frame, lid_r, lid_l, motors, obstacles):
    # Right motor body: x 6..45.5, y -45.2..-2.9, z -47.9..-5.6.
    # Lid panel is 5.2 mm, with a 3.0 mm spine down the middle.
    panel = box(8, 44, -46, -2, -4.75, 0.45)
    spine = box(15, 37, -40, -8, 0.2, 3.2)
    add_r = panel.fuse(spine).cut(motors["SideMotorR"]).cut(frame)
    add_l = add_r.mirror(V(0, 0, 0), V(1, 0, 0)).cut(motors["SideMotorL"]).cut(frame)
    # Two cheeks, 5.4 mm deep, stop the body. The middle stays open so the shaft
    # and the boss can drop through. A bar under the shaft ties the cheeks.
    cheeks = box(46.15, 51.6, -48.2, 0.4, -20.0, -5.4)
    cheeks = cheeks.cut(box(44.0, 53.0, -36.0, -12.2, -42.0, 24.0))
    rail = box(48.0, 51.6, -48.2, 0.4, -34.2, -30.6)
    stop_r = cheeks.fuse(rail).cut(motors["SideMotorR"]).cut(lid_r)
    stop_l = stop_r.mirror(V(0, 0, 0), V(1, 0, 0)).cut(motors["SideMotorL"]).cut(lid_l)
    for dist in (15, 25, 35, 50):
        lowered = frame.copy()
        lowered.translate(V(0, 0, -dist))
        add_r = add_r.cut(lowered)
        add_l = add_l.cut(lowered)
    say("side top " + bb(add_r))
    say(f"  stop motor {overlap(stop_r, motors['SideMotorR']):.0f} frame {overlap(stop_r, frame):.0f}")
    for label, addition, lid, motor, out_dir in (
        ("R", add_r, lid_r, motors["SideMotorR"], V(1, 0, 0)),
        ("L", add_l, lid_l, motors["SideMotorL"], V(-1, 0, 0)),
    ):
        into_lid = overlap(addition, lid)
        into_motor = overlap(addition, motor)
        into_frame = overlap(addition, frame)
        say(f"  cap {label} lid {into_lid:.0f} motor {into_motor:.0f} frame {into_frame:.0f}")
        if into_motor > 2:
            fail(f"side cap {label} intersects the motor {into_motor:.0f}")
        if into_lid < 80:
            fail(f"side cap {label} does not join the lid {into_lid:.0f}")
        if into_frame > 20:
            fail(f"side cap {label} hits the frame {into_frame:.0f}")
    held_frame = frame.fuse(stop_r).fuse(stop_l)
    if not one_solid(held_frame, "frame with side lips", frame.Volume + 200):
        return None
    lids = {}
    for label, addition, lid in (("R", add_r, lid_r), ("L", add_l, lid_l)):
        fused = lid.fuse(addition)
        if not one_solid(fused, f"lid {label}", lid.Volume + 200):
            return None
        lids[label] = fused
    for label, motor, out_dir in (("R", motors["SideMotorR"], V(1, 0, 0)), ("L", motors["SideMotorL"], V(-1, 0, 0))):
        held = fuse_all([clip(held_frame, motor, 30), lids[label]])
        worst, text = path(motor, V(0, 0, 1), (10, 25, 45), clip(held_frame, motor, 55))
        say(f"  side {label} drop {text}")
        if worst > 30:
            fail(f"side {label} cannot drop in through the hatch")
        up = overlap(motor.copy().translate(V(0, 0, 2)), held)
        out = overlap(motor.copy().translate(out_dir * 2), held)
        say(f"  side {label} held up {up:.0f} out {out:.0f}")
        if up < 700:
            fail(f"side {label} lid does not stop the lift {up:.0f}")
        if out < 180:
            fail(f"side {label} shaft end is still open {out:.0f}")
        pinion_name = "GArmPinion" + label
        pinion = next((shape for name, shape in obstacles if name == pinion_name), None)
        if pinion is not None:
            worst, text = path(pinion, V(0, 0, 1), (15, 40), clip(held_frame, motor, 55))
            say(f"  pinion {label} rises with the motor {text}")
            if worst > 40:
                fail(f"side pinion {label} cannot come out with the motor")
        must_clear(f"side cap {label}", lids[label], obstacles)
        old = overlap(lid_r if label == "R" else lid_l, held_frame)
        new = overlap(lids[label], held_frame)
        say(f"  lid {label} on frame was {old:.0f} now {new:.0f}")
        if new > 2:
            fail(f"lid {label} now collides with the frame")
        for dist in (10, 25, 45):
            lifted = lids[label].copy()
            lifted.translate(V(0, 0, dist))
            hit = overlap(lifted, held_frame)
            say(f"  lid {label} lift {dist} {hit:.0f}")
            if hit > 30:
                fail(f"lid {label} cannot lift off past {dist} mm")
    if any(item.startswith("side") or item.startswith("lid") for item in FAILS):
        return None
    return lids["R"], lids["L"], held_frame


def shave_moving(shape, frame, label):
    """Cut off whatever would meet the frame as the cradle swings about Y."""
    for angle in (-90, -75, -60, -45, -30, 30, 45, 60, 75, 90):
        spun = shape.copy()
        spun.rotate(V(0, 0, 0), V(0, 1, 0), angle)
        hit = spun.common(frame)
        if hit.Volume < 0.3:
            continue
        hit.rotate(V(0, 0, 0), V(0, 1, 0), -angle)
        trial = shape.cut(hit)
        if (not trial.isValid()) or (not trial.Solids):
            continue
        parts = [item for item in trial.Solids if item.Volume > 40]
        if not parts:
            continue
        shape = parts[0] if len(parts) == 1 else fuse_all(parts)
        say(f"  shaved {label} {angle} {hit.Volume:.0f}")
    return shape


def build_ws(frame, case, motor, obstacles):
    # Body x -21.2..21.2, rear face y 19.5, shaft face y 59, bottom z -54.2, top z -11.9.
    mouth = box(-22.2, 22.2, 6, 21.2, -55.2, -11.1)
    opened = case.cut(mouth)
    if not one_solid(opened, "case mouth", case.Volume - 20000):
        return None
    say(f"  mouth removed {case.Volume - opened.Volume:.0f}")
    # 4.0 mm floor. The connector pocket stays open at the rear.
    floor = box(-24.0, 24.0, 25.0, 53.0, -58.9, -54.9)
    floor = floor.cut(box(-11.0, 11.0, 17.5, 32.0, -66.0, -54.4))
    ear_p = box(21.9, 29.2, 28.0, 52.0, -58.9, -46.0)
    ear_n = box(-29.2, -21.9, 28.0, 52.0, -58.9, -46.0)
    # The battery is not centered: it reaches x -18.3 on the left and only
    # x 11.7 on the right. The right tooth can be wide. The left one stays
    # outside the battery. Each is a 5 mm side band with a 4.6 mm tooth.
    tooth_r = box(12.3, 21.15, 14.6, 19.25, -18.4, -12.2)
    bridge_r = box(19.4, 24.4, 15.2, 19.2, -16.4, -12.5)
    band_r = box(22.4, 27.8, 15.0, 56.0, -16.4, -13.2)
    root_r = box(22.4, 34.0, 48.0, 58.0, -22.0, -12.2)
    # The battery leaves 2.3 mm behind the motor. The lip fills that gap, 1.8 mm
    # thick, and the side bands are what give it a root.
    lip = box(-21.2, 21.1, 17.48, 19.28, -17.2, -12.3)
    tooth_l = box(-21.9, -18.7, 14.6, 19.25, -18.4, -12.2)
    bridge_l = box(-24.8, -19.6, 15.2, 19.2, -16.4, -12.5)
    band_l = box(-28.2, -22.6, 15.0, 56.0, -16.4, -13.2)
    root_l = box(-34.0, -22.6, 48.0, 58.0, -22.0, -12.2)
    # A slot around each band, stopping at the root, so the band is a tongue.
    opened = opened.cut(box(22.2, 31.0, 13.5, 47.5, -19.0, -11.2))
    opened = opened.cut(box(-31.0, -22.2, 13.5, 47.5, -19.0, -11.2))
    hooks = fuse_all([
        tooth_r, bridge_r, band_r, root_r, lip, tooth_l, bridge_l, band_l, root_l,
    ]).cut(motor)
    for name, part in (("floor", floor), ("ear+", ear_p), ("hooks", hooks)):
        say(f"  {name} motor {overlap(part, motor):.0f} case {overlap(part, opened):.0f}")
    base = shave_moving(fuse_all([floor, ear_p, ear_n]), frame, "floor")
    hooks = shave_moving(hooks, frame, "hook")
    saddle = fuse_all([base, hooks])
    say("ws saddle " + bb(saddle))
    say(f"  saddle vs motor {overlap(saddle, motor):.0f} vs opened case {overlap(saddle, opened):.0f}")
    if overlap(saddle, motor) > 2:
        fail("ws saddle intersects the motor")
    if overlap(saddle, opened) < 150:
        fail("ws saddle does not join the cradle")
    fused = opened.fuse(saddle)
    if len(fused.Solids) != 1:
        sizes = ", ".join(f"{item.Volume:.0f}" for item in sorted(fused.Solids, key=lambda item: -item.Volume)[:8])
        say(f"  case solids {sizes}")
    if not one_solid(fused, "case retained", opened.Volume + 500):
        fused = None
    holder = fuse_all([opened, base, hooks])
    # The motor goes into the cradle on the bench. Hold both tongues up 8 mm.
    lifted = hooks.copy()
    lifted.translate(V(0, 0, 7.6))
    released = fuse_all([opened, base, lifted])
    local = clip(motor, motor, 5)
    worst, text = path(motor, V(0, -1, 0), (0, 8, 20, 35, 55), released)
    say(f"  ws slide in from the rear, lip lifted {text}")
    if worst > 40:
        fail("ws motor cannot slide in from the rear")
    down = overlap(motor.copy().translate(V(0, 0, -2)), holder)
    back = overlap(motor.copy().translate(V(0, -2, 0)), holder)
    say(f"  ws held down {down:.0f} back {back:.0f}")
    if down < 1000:
        fail(f"ws floor does not support the motor {down:.0f}")
    if back < 150:
        fail(f"ws lip does not stop the rear {back:.0f}")
    if fused is not None:
        must_clear("ws case", fused, obstacles)
    swing_saddle(saddle, frame, obstacles)
    if fused is None or any(item.startswith("ws") for item in FAILS):
        return None
    return fused


def swing_saddle(saddle, frame, obstacles):
    # The cradle turns about the ball's Y axis. The stub is on that axis.
    axis = V(0, 0, 0)
    say(f"  swing axis {axis.x:.1f} {axis.z:.1f}")
    blockers = [("frame", frame)] + [(name, shape) for name, shape in obstacles if name.startswith("Shell") or name.startswith("GCnc")]
    worst = 0.0
    for angle in (-90, -60, -30, 30, 60, 90):
        spun = saddle.copy()
        spun.rotate(axis, V(0, 1, 0), angle)
        for name, shape in blockers:
            hit = overlap(spun, shape)
            worst = max(worst, hit)
            if hit > 0.5:
                say(f"  saddle at {angle} touches {name} {hit:.0f}")
            if hit > 1:
                fail(f"ws saddle hits {name} at swing {angle} {hit:.0f}")
    say(f"  saddle swing worst {worst:.0f}")
    return worst <= 5


def relieve_slide(frame, motor, direction):
    """Shave a small old rub so the motor can slide in without scraping."""
    pads = []
    for dist in (8, 20, 40):
        sample = motor.copy()
        sample.translate(unit(direction) * dist)
        rub = frame.common(sample)
        if rub.Volume < 1:
            continue
        bounds = rub.BoundBox
        say(
            f"  rub {dist:.0f} {rub.Volume:.0f} "
            f"size {bounds.XLength:.1f} {bounds.YLength:.1f} {bounds.ZLength:.1f}"
        )
        if bounds.XLength < 15 and bounds.YLength < 15 and bounds.ZLength < 15:
            pads.append(box(
                bounds.XMin - 0.7, bounds.XMax + 0.7,
                bounds.YMin - 0.7, bounds.YMax + 0.7,
                bounds.ZMin - 0.7, bounds.ZMax + 0.7,
            ))
    if not pads:
        return frame
    tool = fuse_all(pads)
    cut = frame.cut(tool)
    if (not cut.isValid()) or len(cut.Solids) != 1 or cut.Volume < frame.Volume - 400:
        say("  relief cut rejected")
        return frame
    say(f"  relief removed {frame.Volume - cut.Volume:.0f}")
    return cut


def build_main(frame, motor, obstacles):
    # Tilt is -40 deg about X. Mouth normal is the tilted -Y.
    n = unit(V(0, -0.7660, 0.6428))
    g = unit(V(0, -0.6428, -0.7660))
    up = unit(V(0, 0.6428, 0.7660))
    back = unit(V(0, 0.7660, -0.6428))
    mouth_c = V(1.3, -46.8, 39.3)
    frame = relieve_slide(frame, motor, n)
    side = slab(V(-0.2, -17.0, 41.9), up, V(1, 0, 0), 15, 12, 0.8, 4.2)
    end = slab(V(-0.2, -14.4, 12.1), back, V(1, 0, 0), 15, 12, 0.8, 4.2)
    tail = slab(V(-19.9, -31.9, 26.8), V(-1, 0, 0), V(0, 1, 0), 11, 11, 0.8, 2.4)
    bridge = box(-21.4, -15.4, -24.5, -15.5, 11.5, 24.5).cut(motor)
    # 3.2 mm strap, 32 mm wide, rounded nose. It crosses the mouth and runs out
    # through the wall so the root is broad. Hold the nose about 8 mm aside.
    hook = clip_bar(mouth_c, n, g, 32.0, 15.5, 56.0, 0.7, 3.2)
    flare = slab(mouth_c + g * 40.0, n, V(1, 0, 0), 20, 8, 0.7, 3.2)
    hook = hook.fuse(flare)
    walls = fuse_all([side, end])
    tail_try = tail.fuse(bridge)
    say(f"  tail bridge motor {overlap(tail_try, motor):.0f} vol {tail_try.Volume:.0f}")
    say("main walls " + bb(walls))
    say("main hook " + bb(hook))
    say(
        f"  walls motor {overlap(walls, motor):.0f} frame {overlap(walls, frame):.0f} "
        f"hook motor {overlap(hook, motor):.0f} frame {overlap(hook, frame):.0f}"
    )
    if overlap(walls, motor) > 2 or overlap(hook, motor) > 2:
        fail("main retainer intersects the seated motor")
    if overlap(walls, frame) < 60:
        fail("main walls do not join the frame")
    if overlap(hook, frame) < 30 and overlap(hook, walls) < 30:
        fail("main tongue does not join the frame")
    fused = frame.fuse(walls)
    if overlap(tail_try, motor) < 1 and len(fused.fuse(tail_try).Solids) == 1:
        walls = walls.fuse(tail_try)
        fused = fused.fuse(tail_try)
        say("  tail joined")
    else:
        say("  tail omitted")
    fused = fused.fuse(hook)
    if not one_solid(fused, "frame retained", frame.Volume + 800):
        fused = None
    near = fuse_all([clip(frame, motor, 20), walls, hook])
    open_near = fuse_all([clip(frame, motor, 70), walls])
    for label, direction, low in (
        ("upper", up, 700),
        ("end", back, 700),
        ("back", V(-1, 0, 0), 200),
        ("mouth", n, 160),
    ):
        moved = motor.copy()
        moved.translate(unit(direction) * 2)
        hit = overlap(moved, near)
        say(f"  main held {label} {hit:.0f}")
        if hit < low:
            fail(f"main {label} is still open {hit:.0f}")
    shaft = motor.copy()
    shaft.translate(V(2, 0, 0))
    shaft_hit = overlap(shaft, near) - overlap(shaft, clip(frame, motor, 20))
    say(f"  main shaft extra {shaft_hit:.0f}")
    worst, text = path(motor, n, (0, 8, 20, 40, 65), open_near)
    say(f"  main slide in, tongue aside {text}")
    if worst > 25:
        fail("main motor cannot slide in through the mouth")
    released = hook.copy()
    released.translate(g * 8.0)
    with_release = open_near.fuse(released)
    worst_r, text_r = path(motor, n, (4, 15, 40), clip(with_release, motor, 70))
    say(f"  main slide with tongue held 8 mm aside {text_r}")
    if worst_r > 25:
        fail("main tongue still blocks the motor when held 8 mm aside")
    if fused is not None:
        must_clear("main frame", fused, obstacles)
    if fused is None or any(item.startswith("main") for item in FAILS):
        return None
    return fused


try:
    main()
except Exception:
    say(traceback.format_exc())
say(f"{len(FAILS)} failures")
os.makedirs(OUT, exist_ok=True)
open(REPORT, "w").write("\n".join(LINES) + "\n")
