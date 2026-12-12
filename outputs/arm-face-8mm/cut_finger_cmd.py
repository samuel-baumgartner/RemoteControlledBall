"""Cut the shoulder clip finger off both arms. Report why it would fail."""
import traceback

import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/no_finger.txt"
BREP = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/arm_nofinger.brep"


def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((float(x0), float(x1)))
    y0, y1 = sorted((float(y0), float(y1)))
    z0, z1 = sorted((float(z0), float(z1)))
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def grow(x0, x1, y0, y1, z0, z1, margin):
    return box(x0 - margin, x1 + margin, y0 - margin, y1 + margin, z0 - margin, z1 + margin)


def rotate_x(shape, deg):
    spun = shape.copy()
    spun.rotate(V(0, 0, 0), V(1, 0, 0), deg)
    return spun


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def fuse_all(parts):
    shape = parts[0]
    for part in parts[1:]:
        shape = shape.fuse(part)
    return shape


def finger(margin=0.0):
    beam = grow(100.3, 102.7, -1.10, 1.10, 7.55, 21.70, margin)
    bridge = grow(100.1, 102.9, -1.10, 3.70, 21.15, 22.70, margin)
    side = grow(100.1, 102.9, 1.25, 3.80, 11.30, 22.70, margin)
    foot = grow(100.1, 102.9, -1.90, 3.80, 8.40, 12.35, margin)
    return rotate_x(fuse_all([beam, bridge, side, foot]), -62.0)


def main():
    lines = []
    try:
        doc = App.openDocument(PATH)
        arm = world(doc.getObject("GArmR"))
        exact = finger(0.0)
        hit = arm.common(exact).Volume
        lines.append(f"finger on arm {hit:.1f} of {exact.Volume:.1f}")
        cutter = finger(0.45)
        cut = arm.cut(cutter)
        bits = [s for s in cut.Solids if s.isValid() and s.Volume > 20]
        lines.append(f"arm solids {len(bits)} drop {arm.Volume - cut.Volume:.1f}")
        for bit in bits:
            boxb = bit.BoundBox
            lines.append(
                f"  vol {bit.Volume:.0f} y {boxb.YMin:.1f}..{boxb.YMax:.1f} "
                f"z {boxb.ZMin:.1f}..{boxb.ZMax:.1f}"
            )
        if len(bits) != 1:
            raise SystemExit("split")
        arm_b = bits[0]
        stub = world(doc.getObject("GSideExtR"))
        seated = arm_b.common(stub).Volume
        leftover = arm_b.common(exact).Volume
        lugs = 0.0
        for base in (0, 90, 180, 270):
            lug = rotate_x(box(98.4, 101.6, -1.20, 1.20, 5.65, 8.90), base)
            lugs += arm_b.common(lug).Volume
        shell = world(doc.getObject("ShellRightJ"))
        shell_hit = arm_b.common(shell).Volume
        lines.append(
            f"seated {seated:.1f} leftover {leftover:.1f} lugs {lugs:.1f} shell {shell_hit:.1f}"
        )
        arm_b.exportBrep(BREP)
        lines.append("brep")
    except Exception:
        lines.append(traceback.format_exc())
    text = "\n".join(lines) + "\n"
    open(OUT, "w").write(text)
    print(text, flush=True)


main()
