"""How far the elbow can pitch and the hand can swing, and what they hit."""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/elbow_dof.txt"
ELBOW = V(110.0, 22.0, -45.0)
HINGE = V(109.2, 0.0, -66.0)


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def spun(shape, origin, axis, deg):
    copy = shape.copy()
    copy.rotate(origin, axis, deg)
    return copy


def overlap(a, b):
    if a.Volume < 1 or b.Volume < 1:
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def main():
    lines = []
    doc = App.openDocument(PATH)
    link = world(doc.getObject("GArmLinkR"))
    arm = world(doc.getObject("GArmR"))
    shell = world(doc.getObject("ShellRightJ"))
    fore = clevis = pin = swing = pulley = None
    rest = []
    for solid in link.Solids:
        box = solid.BoundBox
        if solid.Volume < 5:
            continue
        if box.ZMin < -100:
            fore = solid
        elif box.XLength > 10 and box.YLength < 8 and box.ZLength < 8 and box.ZMin < -40:
            pin = solid
        elif box.YLength > 20 and box.ZLength < 8 and box.XLength < 8:
            swing = solid
        elif solid.Volume > 1500 and box.ZMin > -90:
            clevis = solid
        elif 400 < solid.Volume < 800 and box.YLength > 15 and box.ZLength > 15:
            pulley = solid
        else:
            rest.append(solid)
    lines.append(
        f"fore {fore is not None} clevis {clevis is not None} pin {pin is not None} "
        f"swing {swing is not None} pulley {pulley is not None} other {len(rest)}"
    )
    if pin is not None:
        b = pin.BoundBox
        lines.append(f"pin x {b.XMin:.1f}..{b.XMax:.1f} y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}")
        ELBOW = V((b.XMin + b.XMax) / 2, (b.YMin + b.YMax) / 2, (b.ZMin + b.ZMax) / 2)
        lines.append(f"elbow center {ELBOW.x:.1f},{ELBOW.y:.1f},{ELBOW.z:.1f}")
    if pulley is not None and clevis is not None:
        lines.append(f"pulley vs clevis {overlap(pulley, clevis):.1f}")
        lines.append(f"pulley vs pin {overlap(pulley, pin):.1f}")
    if fore is not None and clevis is not None:
        lines.append(f"fore vs clevis rest {overlap(fore, clevis):.1f}")
    if pin is not None and arm is not None:
        lines.append(f"pin vs arm {overlap(pin, arm):.1f}")
    if clevis is not None:
        lines.append(f"clevis vs arm {overlap(clevis, arm):.1f}")
        lines.append(f"clevis vs shell {overlap(clevis, shell):.1f}")

    # Pitch: clevis, forearm, swing pin and the stop move together about the elbow pin.
    pitching = Part.makeCompound([s for s in (clevis, fore, swing) if s is not None])
    lines.append("pitch about X")
    for deg in (0, 15, 30, 45, -15, -30, -45):
        moved = spun(pitching, ELBOW, V(1, 0, 0), deg)
        lines.append(
            f"  {deg:+d} arm {overlap(moved, arm):.0f} shell {overlap(moved, shell):.0f} "
            f"pin {overlap(moved, pin):.0f}"
        )

    # Yaw: only the forearm, about the hand pin.
    lines.append("yaw about Y")
    for deg in (0, 20, 40, 60, 70, -20, -40):
        moved = spun(fore, HINGE, V(0, 1, 0), deg)
        lines.append(
            f"  {deg:+d} clevis {overlap(moved, clevis):.0f} arm {overlap(moved, arm):.0f} "
            f"shell {overlap(moved, shell):.0f}"
        )
    text = "\n".join(lines) + "\n"
    open(OUT, "w").write(text)
    print(text, flush=True)


main()
