"""Close-up of the shoulder clip finger, then cut it off both arms."""
import os
import re
import time

import FreeCAD as App
import FreeCADGui as Gui
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
SIDE = os.path.join(OUT, "no_finger.FCStd")
LOG = os.path.join(OUT, "no_finger.txt")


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


def set_world(obj, shape):
    placed = shape.copy()
    placed.Placement = obj.getGlobalPlacement().inverse() * placed.Placement
    obj.Shape = placed
    obj.purgeTouched()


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


def frame(view):
    view.setCameraType("Orthographic")
    Gui.updateGui()
    view.fitAll()
    Gui.updateGui()
    camera = view.getCamera()
    camera = re.sub(r"(?m)^(\s*nearDistance)\s+[^\n]+", r"\g<1> 0.1", camera)
    camera = re.sub(r"(?m)^(\s*farDistance)\s+[^\n]+", r"\g<1> 5000", camera)
    view.setCamera(camera)
    view.redraw()
    Gui.updateGui()
    time.sleep(0.3)


def show(doc, names):
    for obj in doc.Objects:
        try:
            obj.ViewObject.Visibility = obj.Name in names
        except Exception:
            pass


def local_chunk(shape):
    window = box(88, 120, -15, 35, -20, 30)
    return shape.common(window)


def main():
    lines = []
    doc = App.openDocument(PATH)
    arm = world(doc.getObject("GArmR"))
    exact = finger(0.0)
    hit = arm.common(exact).Volume
    lines.append(f"finger on arm {hit:.1f} of {exact.Volume:.1f}")
    bb = exact.BoundBox
    lines.append(
        f"finger x {bb.XMin:.1f}..{bb.XMax:.1f} y {bb.YMin:.1f}..{bb.YMax:.1f} "
        f"z {bb.ZMin:.1f}..{bb.ZMax:.1f}"
    )
    if hit < 40:
        raise SystemExit("the clip finger is not on the arm")

    shown = {}
    for obj in doc.Objects:
        try:
            shown[obj.Name] = obj.ViewObject.Visibility
        except Exception:
            pass

    mark = doc.addObject("Part::Feature", "FingerMark")
    mark.Shape = local_chunk(arm).fuse(local_chunk(world(doc.getObject("ShellRightJ"))))
    doc.recompute()
    Gui.updateGui()
    view = Gui.activeDocument().activeView()
    show(doc, {"FingerMark"})
    try:
        mark.ViewObject.ShapeColor = (0.6, 0.1, 0.9)
    except Exception:
        pass
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "finger_before.png"), 900, 700, "White")

    cutter = finger(0.45)
    cut = arm.cut(cutter)
    bits = [s for s in cut.Solids if s.isValid() and s.Volume > 20]
    lines.append(f"arm solids {len(bits)} drop {arm.Volume - cut.Volume:.1f}")
    if len(bits) != 1:
        raise SystemExit(f"arm split into {len(bits)}")
    arm_b = bits[0]
    left = arm_b.mirror(V(0, 0, 0), V(1, 0, 0))
    stub = world(doc.getObject("GSideExtR"))
    seated = arm_b.common(stub).Volume
    lines.append(f"still seated {seated:.1f}")
    if seated < 5:
        raise SystemExit("arm no longer sits on the stub")
    leftover = arm_b.common(exact).Volume
    lines.append(f"finger left {leftover:.1f}")
    if leftover > 8:
        raise SystemExit("finger still on the arm")
    lugs = 0.0
    for base in (0, 90, 180, 270):
        lug = rotate_x(box(98.4, 101.6, -1.20, 1.20, 5.65, 8.90), base)
        lugs += arm_b.common(lug).Volume
    lines.append(f"lugs {lugs:.1f}")
    if lugs < 20:
        raise SystemExit("lugs were cut off with the finger")

    set_world(doc.getObject("GArmR"), arm_b)
    set_world(doc.getObject("GArmL"), left)
    doc.removeObject("FingerMark")
    doc.recompute()

    mark = doc.addObject("Part::Feature", "FingerMark")
    mark.Shape = local_chunk(world(doc.getObject("GArmR"))).fuse(
        local_chunk(world(doc.getObject("ShellRightJ")))
    )
    doc.recompute()
    Gui.updateGui()
    show(doc, {"FingerMark"})
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "finger_after.png"), 900, 700, "White")
    doc.removeObject("FingerMark")

    for obj in doc.Objects:
        if obj.Name in shown:
            try:
                obj.ViewObject.Visibility = shown[obj.Name]
            except Exception:
                pass
    if os.path.exists(SIDE):
        os.remove(SIDE)
    doc.saveAs(SIDE)
    text = "\n".join(lines) + "\n"
    open(LOG, "w").write(text)
    print(text, flush=True)
    os._exit(0)


main()
