"""Where a second 69 x 54 x 9.8 CNC shield can sit."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
LEN, WID, PCB, COMP, KO = 69.0, 54.0, 1.6, 8.2, 1.3
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/two_shields.txt"


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def board_at(x0, y0, z0, axes="xyz"):
    """PCB at the low end of the thickness axis. axes is the order of (length, width, thickness)."""
    spans = {"x": LEN, "y": WID, "z": PCB + COMP}
    order = axes
    # Build in local xyz then map. Length along first letter, width along second, thickness along third.
    a, b, c = order
    slab_c = PCB
    comp_c = COMP
    # local box: u length, v width, n thickness
    def place(u0, u1, v0, v1, n0, n1):
        origin = {"x": x0, "y": y0, "z": z0}
        size = {a: u1 - u0, b: v1 - v0, c: n1 - n0}
        base = {
            a: origin[a] + u0,
            b: origin[b] + v0,
            c: origin[c] + n0,
        }
        return Part.makeBox(size["x"], size["y"], size["z"], V(base["x"], base["y"], base["z"]))

    slab = place(0, LEN, 0, WID, 0, PCB)
    comp = place(0, LEN, KO, WID - KO, PCB, PCB + COMP)
    return slab.fuse(comp)


def overlap(a, b):
    if a.isNull() or b.isNull() or a.Volume < 1 or b.Volume < 1:
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def main():
    lines = []
    doc = App.openDocument(PATH)
    shapes = {}
    for obj in doc.Objects:
        if not hasattr(obj, "Shape") or obj.Shape.isNull():
            continue
        if obj.Shape.Volume < 50:
            continue
        try:
            shapes[obj.Name] = world(obj)
        except Exception:
            continue
    interesting = [
        "GCncShield1", "PendulumFrame", "ShellRightJ", "ShellLeftJ",
        "GBoard_steck", "GBoard_stepdown", "Battery", "MainMotor", "WSMotor",
        "SideMotorR", "SideMotorL", "GElbowR", "GElbowL", "GCoins",
        "GArmR", "GArmL", "CapR", "CapL",
    ]
    for name in interesting:
        if name not in shapes:
            lines.append(f"missing {name}")
            continue
        b = shapes[name].BoundBox
        lines.append(
            f"{name} {b.XLength:.1f}x{b.YLength:.1f}x{b.ZLength:.1f} "
            f"x {b.XMin:.1f}..{b.XMax:.1f} y {b.YMin:.1f}..{b.YMax:.1f} "
            f"z {b.ZMin:.1f}..{b.ZMax:.1f}"
        )
    shield = shapes["GCncShield1"]
    sb = shield.BoundBox
    blockers = [shapes[n] for n in interesting if n in shapes and n != "GCncShield1"]

    def report(tag, trial):
        bb = trial.BoundBox
        corner = max(
            V(bb.XMin, bb.YMin, bb.ZMin).Length,
            V(bb.XMin, bb.YMin, bb.ZMax).Length,
            V(bb.XMin, bb.YMax, bb.ZMin).Length,
            V(bb.XMin, bb.YMax, bb.ZMax).Length,
            V(bb.XMax, bb.YMin, bb.ZMin).Length,
            V(bb.XMax, bb.YMin, bb.ZMax).Length,
            V(bb.XMax, bb.YMax, bb.ZMin).Length,
            V(bb.XMax, bb.YMax, bb.ZMax).Length,
        )
        hits = []
        total = 0.0
        for name in interesting:
            if name not in shapes or name == "GCncShield1":
                continue
            vol = overlap(trial, shapes[name])
            if vol > 1.0:
                hits.append(f"{name}:{vol:.0f}")
                total += vol
        lines.append(
            f"{tag} corner {corner:.1f} hits {total:.0f} "
            f"z {bb.ZMin:.1f}..{bb.ZMax:.1f} y {bb.YMin:.1f}..{bb.YMax:.1f} "
            + " ".join(hits[:8])
        )

    # Same footprint, stacked above the existing board.
    for gap in (0.0, 2.0, 6.0):
        trial = shield.copy()
        trial.translate(V(0, 0, sb.ZLength + gap))
        report(f"stack+{gap:.0f}", trial)
    # Same footprint, under it.
    trial = shield.copy()
    trial.translate(V(0, 0, -(sb.ZLength + 2)))
    report("stack-2", trial)

    text = "\n".join(lines) + "\n"
    open(OUT, "w").write(text)
    print(text, flush=True)
    return
    # Coarse search, board flat, length along X, same size as v2.
    # Center stays inside r=70 so the 69 x 54 board can still fit the shell.
    best = []
    for z0 in range(-40, 50, 10):
        for y0 in range(-40, 30, 10):
            for x0 in (-34.5, 0.0):
                trial = board_at(x0, y0, z0, "xyz")
                bb = trial.BoundBox
                if max(abs(bb.XMin), abs(bb.XMax), abs(bb.YMin), abs(bb.YMax), abs(bb.ZMin), abs(bb.ZMax)) > 96:
                    continue
                # Skip the occupied tray footprint.
                if abs(x0 + 34.5) < 1 and abs(y0 + 32) < 1 and abs(z0 - sb.ZMin) < 12:
                    continue
                total = 0.0
                worst = ""
                for name, solid in (
                    ("frame", shapes.get("PendulumFrame")),
                    ("shellR", shapes.get("ShellRightJ")),
                    ("shellL", shapes.get("ShellLeftJ")),
                    ("shield", shield),
                    ("batt", shapes.get("Battery")),
                    ("steck", shapes.get("GBoard_steck")),
                    ("step", shapes.get("GBoard_stepdown")),
                    ("main", shapes.get("MainMotor")),
                    ("ws", shapes.get("WSMotor")),
                    ("elbowR", shapes.get("GElbowR")),
                    ("elbowL", shapes.get("GElbowL")),
                ):
                    if solid is None:
                        continue
                    vol = overlap(trial, solid)
                    if vol > total:
                        worst = f"{name}:{vol:.0f}"
                    total += max(vol, 0)
                    if total > 500:
                        break
                if total < 500:
                    best.append((total, f"x0 {x0:.0f} y0 {y0:.0f} z0 {z0:.0f} hit {total:.0f} {worst}"))
    best.sort()
    lines.append(f"candidates {len(best)}")
    lines.extend(item[1] for item in best[:12])
    text = "\n".join(lines) + "\n"
    open(OUT, "w").write(text)
    print(text, flush=True)


main()
