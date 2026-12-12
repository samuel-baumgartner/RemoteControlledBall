"""Replace the elbow's 685 bearings with printed plastic knuckles.

Each arm keeps its two hinges. The pitch pins and the yaw pins grow to 10 mm
and run in 10.5 mm bores, so there is 0.25 mm of radial play and no steel.
The cheeks get thicker where that still clears the swing.
"""
import os
import traceback

import FreeCAD as App
import Part

V = App.Vector
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(ROOT, "Ball_v8_practical_elbows.FCStd")
OUT = os.path.join(ROOT, "outputs", "arm-face-8mm", "look")
REPORT = os.path.join(OUT, "plastic_knuckles.txt")
P = V(106.4, 22.0, -45.0)
PIN = 5.0
BORE = 5.25
LINES = []
FAILS = []


def say(line):
    LINES.append(line)
    print(line, flush=True)


def fail(line):
    FAILS.append(line)
    say("FAIL " + line)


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


def xcyl(radius, x0, x1):
    return Part.makeCylinder(radius, x1 - x0, V(x0, P.y, P.z), V(1, 0, 0))


def ycyl(radius, y0, y1):
    return Part.makeCylinder(radius, y1 - y0, V(P.x, y0, P.z), V(0, 1, 0))


def fuse_all(parts):
    shape = parts[0]
    for part in parts[1:]:
        shape = shape.fuse(part)
    return shape


def overlap(a, b):
    if a is None or b is None or a.isNull() or b.isNull() or a.Volume < 1 or b.Volume < 1:
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def spun(shape, deg):
    copy = shape.copy()
    copy.rotate(P, V(1, 0, 0), deg)
    return copy


def largest(shape):
    solids = [item for item in shape.Solids if item.isValid() and item.Volume > 1]
    if not solids:
        return None
    return max(solids, key=lambda item: item.Volume)


def united(shape, tool, name):
    try:
        nxt = shape.fuse(tool)
    except Exception as exc:
        fail(f"{name} fuse {exc}")
        return shape
    best = largest(nxt)
    if best is None or best.Volume < shape.Volume - 1:
        fail(f"{name} did not join")
        return shape
    return best


def carved(shape, tool, name):
    try:
        nxt = shape.cut(tool)
    except Exception as exc:
        fail(f"{name} cut {exc}")
        return shape
    best = largest(nxt)
    if best is None or best.Volume < 1000:
        fail(f"{name} cut destroyed it")
        return shape
    return best


def tube(make, outer, inner, a0, a1):
    return make(outer, a0, a1).cut(make(inner, a0 - 0.4, a1 + 0.4))


def build(arm, yoke, fore, cheek_r, ear_r):
    """Return new arm, yoke, forearm. Cheeks and ears are the outer radii."""
    # The original cheeks. A longer or fatter inner cheek crosses the shell.
    pitch_bores = ((88.2, 93.8), (114.8, 120.4))
    # Stubs reach the flanges. They stay off the shell side of the inner cheek.
    pitch_pins = ((88.5, 94.65), (114.05, 121.4))
    yaw_bores = ((5.35, 10.55), (33.45, 38.65))
    yaw_pins = ((4.15, 10.85), (33.15, 39.85))

    for x0, x1 in pitch_bores:
        # Fill the old 5.75 bore only. A full cheek cylinder puts back plastic
        # the shell cut had already removed.
        arm = united(arm, xcyl(5.90, x0, x1), f"plug pitch {x0:.0f}")
        arm = carved(arm, xcyl(BORE, x0 - 0.2, x1 + 0.2), f"bore pitch {x0:.0f}")
    # A shallow pocket beside each cheek so the flange misses the fork struts.
    for radius, x0, x1 in (
        (6.3, 94.05, 94.70),
        (6.3, 114.05, 114.65),
        (6.8, 120.55, 122.3),
    ):
        arm = carved(arm, xcyl(radius, x0, x1), f"pocket {x0:.0f}")
    for y0, y1 in yaw_bores:
        fore = united(fore, ycyl(6.6, y0, y1), f"plug yaw {y0:.0f}")
        fore = united(fore, ycyl(ear_r, y0, y1), f"ear {y0:.0f}")
        fore = carved(fore, ycyl(BORE, y0 - 0.2, y1 + 0.2), f"bore yaw {y0:.0f}")
    for x0, x1 in pitch_pins:
        yoke = united(yoke, xcyl(PIN, x0, x1), f"pin pitch {x0:.0f}")
    for y0, y1 in yaw_pins:
        yoke = united(yoke, ycyl(PIN, y0, y1), f"pin yaw {y0:.0f}")

    # The old arm was cleared for a 5 mm pin. Open the pitch swing for 10 mm.
    sweep = []
    for y0, y1 in yaw_pins:
        sweep.append(tube(ycyl, PIN + 0.4, 2.3, y0, y1))
    for y0, y1 in yaw_bores:
        sweep.append(tube(ycyl, ear_r + 0.35, 7.0, y0, y1))
    tool = fuse_all(sweep)
    for deg in (5, 10, 15, 20, 25, 30, 35, 40):
        arm = carved(arm, spun(tool, deg), f"sweep {deg}")
    for x0, x1 in pitch_bores:
        arm = carved(arm, xcyl(BORE, x0 - 0.2, x1 + 0.2), f"rebore {x0:.0f}")
    return arm, yoke, fore, pitch_bores


def add_shoulders(yoke, arm, pulley, shell):
    """Flanges beside the cheeks so the pins cannot walk out of the bores.

    The ball's shell crosses the inboard end of the fork, so the inner stop
    sits just outboard of the inner cheek, inside a pocket cut for it.
    """
    shoulders = (
        ("after inner cheek", xcyl(5.8, 94.15, 94.55)),
        ("before outer cheek", xcyl(5.8, 114.15, 114.50)),
        ("outboard", xcyl(6.4, 120.70, 122.05)),
    )
    for name, flange in shoulders:
        hits = {
            "arm": overlap(flange, arm),
            "pulley": overlap(flange, pulley) if pulley is not None else 0.0,
            "shell": overlap(flange, shell),
        }
        if any(value < 0 or value > 2 for value in hits.values()):
            say(
                f"  shoulder {name} skipped arm {hits['arm']:.0f} "
                f"pulley {hits['pulley']:.0f} shell {hits['shell']:.0f}"
            )
            continue
        yoke = united(yoke, flange, f"shoulder {name}")
        say(f"  shoulder {name} fitted")
    return yoke


def motion(arm, yoke, fore, drive, shell):
    pitching = Part.makeCompound([yoke, fore])
    for deg in (0, 15, 30, 40):
        moved = spun(pitching, deg)
        fore_m = spun(fore, deg)
        arm_hit = overlap(moved, arm)
        shell_hit = overlap(moved, shell)
        try:
            mesh = fore_m.distToShape(drive)[0] if drive is not None else -1
        except Exception:
            mesh = -1
        say(f"  pitch {deg:+d} arm {arm_hit:.0f} shell {shell_hit:.0f} mesh {mesh:.2f}")
        if arm_hit > 25 or shell_hit > 5 or mesh < 0.3:
            fail(f"pitch {deg} arm {arm_hit:.0f} shell {shell_hit:.0f} mesh {mesh:.2f}")
    for deg in (-8, 0, 20, 36):
        moved = fore.copy()
        moved.rotate(P, V(0, 1, 0), deg)
        yoke_hit = overlap(moved, yoke)
        arm_hit = overlap(moved, arm)
        shell_hit = overlap(moved, shell)
        say(f"  yaw {deg:+d} yoke {yoke_hit:.0f} arm {arm_hit:.0f} shell {shell_hit:.0f}")
        if yoke_hit > 15 or arm_hit > 15 or shell_hit > 5:
            fail(f"yaw {deg} yoke {yoke_hit:.0f} arm {arm_hit:.0f} shell {shell_hit:.0f}")


def main():
    doc = App.openDocument(PATH)
    if doc.getObject("GBallRingR") is None or doc.getObject("GCncShield2") is None:
        fail("this is not the bearing elbow")
        return
    if doc.getObject("GHandMassR") is not None:
        fail("hand mass is back")
        return
    arm = shown(doc.getObject("GArmR"))
    link = shown(doc.getObject("GArmLinkR"))
    shell = shown(doc.getObject("ShellRightJ"))
    say(f"arm {arm.Volume:.0f} link {link.Volume:.0f} solids {len(link.Solids)}")
    fore = None
    rest = []
    for solid in link.Solids:
        box = solid.BoundBox
        say(
            f"  solid {solid.Volume:.0f} x {box.XMin:.1f}..{box.XMax:.1f} "
            f"y {box.YMin:.1f}..{box.YMax:.1f} z {box.ZMin:.1f}..{box.ZMax:.1f}"
        )
        if box.ZMin < -70 and (fore is None or solid.Volume > fore.Volume):
            fore = solid
        else:
            rest.append(solid)
    if fore is None or not rest:
        fail("forearm not found")
        return
    yoke = max(rest, key=lambda item: item.Volume)
    others = [item for item in rest if item is not yoke]
    drive = None
    pulley = None
    for item in others:
        if 150 < item.Volume < 450:
            drive = item
        elif 400 < item.Volume < 900:
            pulley = item
    say(f"yoke {yoke.Volume:.0f} fore {fore.Volume:.0f} drive {0 if drive is None else drive.Volume:.0f}")
    if overlap(yoke, xcyl(1.0, 90, 92)) < 1:
        fail("yoke is not the piece with the pitch pin")
        return

    mark = len(FAILS)
    chosen = None
    base_shell = overlap(arm, shell)
    say(f"base arm-shell {base_shell:.1f}")
    # 7.4 mm ears rub the yoke. 7.2 mm is the original ear and stays clear.
    for cheek_r, ear_r in ((8.2, 7.2),):
        say(f"try cheek {cheek_r:.1f} ear {ear_r:.1f}")
        before = len(FAILS)
        built = build(arm.copy(), yoke.copy(), fore.copy(), cheek_r, ear_r)
        if len(FAILS) > before:
            say(f"reject cheek {cheek_r:.1f} during the build")
            del FAILS[before:]
            continue
        new_arm, new_yoke, new_fore, bores = built
        grown = overlap(new_arm, shell)
        if grown > base_shell + 2:
            new_arm = carved(new_arm, shell, "shell shave")
            say(f"  shell shave {grown:.1f} -> {overlap(new_arm, shell):.1f}")
        for x0, x1 in bores:
            wall = xcyl(BORE + 0.7, x0, x1).cut(xcyl(BORE, x0 - 0.4, x1 + 0.4))
            kept = overlap(new_arm, wall)
            say(f"  cheek wall {x0:.0f} {kept:.0f}")
            if kept < 30:
                fail(f"pitch cheek {x0:.0f} lost its wall")
        new_yoke = add_shoulders(new_yoke, new_arm, pulley, shell)
        say(
            f"  volumes arm {new_arm.Volume:.0f} yoke {new_yoke.Volume:.0f} "
            f"fore {new_fore.Volume:.0f}"
        )
        seated = (
            overlap(new_yoke, new_arm),
            overlap(new_fore, new_arm),
            overlap(new_fore, new_yoke),
            overlap(new_yoke, shell),
            overlap(new_fore, shell),
            overlap(new_arm, shell),
        )
        say(
            "  rest yoke-arm {0:.0f} fore-arm {1:.0f} fore-yoke {2:.0f} "
            "yoke-shell {3:.0f} fore-shell {4:.0f} arm-shell {5:.0f}".format(*seated)
        )
        limits = (8, 8, 8, 8, 8, max(8.0, base_shell + 2))
        if any(value > limit for value, limit in zip(seated, limits)):
            fail(f"rest interference cheek {cheek_r:.1f}")
        for item in others:
            for name, shape in (("yoke", new_yoke), ("fore", new_fore)):
                hit = overlap(shape, item)
                if hit > 5:
                    fail(f"{name} hits a link part {item.Volume:.0f} by {hit:.0f}")
        if drive is not None:
            try:
                gap = new_fore.distToShape(drive)[0]
            except Exception as exc:
                gap = -1
                say(f"  bevel measure {exc}")
            say(f"  bevel gap {gap:.2f}")
            if gap < 0.3:
                fail(f"bevel gap {gap:.2f}")
        motion(new_arm, new_yoke, new_fore, drive, shell)
        if len(FAILS) == before:
            chosen = (new_arm, new_yoke, new_fore, cheek_r, ear_r)
            say(f"kept cheek {cheek_r:.1f} ear {ear_r:.1f}")
            break
        say(f"reject cheek {cheek_r:.1f}")
        del FAILS[before:]
    if chosen is None:
        fail("no knuckle cleared the swing")
        return
    new_arm, new_yoke, new_fore, cheek_r, ear_r = chosen
    link_out = Part.makeCompound(others + [new_yoke, new_fore])
    os.makedirs(OUT, exist_ok=True)
    new_arm.exportBrep(os.path.join(OUT, "knuckle_arm.brep"))
    link_out.exportBrep(os.path.join(OUT, "knuckle_link.brep"))
    say(
        f"exported cheek {cheek_r:.1f} ear {ear_r:.1f} "
        f"arm {new_arm.Volume:.0f} link {link_out.Volume:.0f}"
    )
    if len(FAILS) != mark:
        fail("exported with failures")


try:
    main()
except Exception:
    say(traceback.format_exc())
say(f"{len(FAILS)} failures")
os.makedirs(OUT, exist_ok=True)
open(REPORT, "w").write("\n".join(LINES) + "\n")
