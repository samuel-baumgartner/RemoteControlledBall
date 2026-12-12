"""Remove the second forearm.

The hand stop was a copy of the whole forearm, frozen at the inward stop
angle, plus a rod tying that copy back to the elbow. That copy is what
reads as a second forearm. Keep the clevis, and put a short pad on it
that the hand meets near 68 degrees.
"""
import os
import re
import time

import FreeCAD as App
import FreeCADGui as Gui
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
SIDE = os.path.join(OUT, "one_forearm.FCStd")
HINGE = V(109.2, 0.0, -66.0)


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def set_world(obj, shape):
    placed = shape.copy()
    placed.Placement = obj.getGlobalPlacement().inverse() * placed.Placement
    obj.Shape = placed
    obj.purgeTouched()


def spun(shape, deg):
    copy = shape.copy()
    copy.rotate(HINGE, V(0, 1, 0), deg)
    return copy


def overlap(a, b):
    if a is None or b is None or a.Volume < 1 or b.Volume < 1:
        return 0.0
    return a.common(b).Volume


def keep(shape):
    return [s for s in shape.Solids if s.isValid() and s.Volume > 3.0]


def fuse_all(parts):
    shape = parts[0]
    for part in parts[1:]:
        shape = shape.fuse(part)
    return shape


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
    time.sleep(0.4)
    view.redraw()


def main():
    doc = App.openDocument(PATH)
    link = world(doc.getObject("GArmLinkR"))
    shell = world(doc.getObject("ShellRightJ"))
    arm = world(doc.getObject("GArmR"))
    fore = None
    ghost = None
    others = []
    for solid in link.Solids:
        if solid.Volume < 5:
            continue
        if solid.BoundBox.ZMin < -100:
            fore = solid
        elif solid.Volume > 2000 and solid.BoundBox.XMin < 50:
            ghost = solid
        else:
            others.append(solid)
    if fore is None or ghost is None:
        raise SystemExit("could not tell the forearm from the stop")

    clevis = ghost.common(Part.makeBox(40, 90, 90, V(102.0, -30, -110)))
    clevis_bits = keep(clevis)
    if len(clevis_bits) != 1:
        raise SystemExit(f"clevis split into {len(clevis_bits)}")
    clevis = clevis_bits[0]

    band = Part.makeCylinder(20, 60, V(109.2, 0, -66), V(0, 1, 0)).cut(
        Part.makeCylinder(8, 64, V(109.2, -2, -66), V(0, 1, 0))
    )
    pad = None
    for deg in (66, 68, 70):
        piece = spun(fore, deg).common(band)
        pad = piece if pad is None else pad.fuse(piece)
    sweep = fore.copy()
    for deg in range(0, 64, 4):
        sweep = sweep.fuse(spun(fore, deg))
    pad = pad.cut(sweep).cut(shell).cut(arm)
    pad_bits = keep(pad)
    if not pad_bits:
        raise SystemExit("stop pad vanished")
    pad = fuse_all(pad_bits)
    if overlap(pad, clevis) < 1.0:
        start = V(109.2, 22.0, -66.0)
        end = pad.CenterOfMass
        direction = end - start
        if direction.Length < 1:
            raise SystemExit("stop pad has no direction")
        bridge = Part.makeCylinder(3.2, direction.Length, start, direction)
        bridge = bridge.cut(sweep).cut(shell).cut(arm)
        pad = pad.fuse(bridge)
    body = fuse_all([clevis, pad])
    body_bits = keep(body)
    if len(body_bits) != 1:
        raise SystemExit(f"stop did not join the clevis ({len(body_bits)} solids)")
    body = body_bits[0]
    box = body.BoundBox
    rest = overlap(body, fore)
    at_stop = overlap(body, spun(fore, 68))
    early = overlap(body, spun(fore, 58))
    shell_hit = overlap(body, shell)
    arm_hit = overlap(body, arm)
    print(
        f"clevis+stop vol {body.Volume:.0f} span {box.XLength:.1f}x{box.YLength:.1f}x{box.ZLength:.1f}"
        f" x {box.XMin:.1f}..{box.XMax:.1f}",
        flush=True,
    )
    print(
        f"rest {rest:.1f} at 68 {at_stop:.1f} at 58 {early:.1f}"
        f" shell {shell_hit:.1f} arm {arm_hit:.1f}",
        flush=True,
    )
    detail = (
        f"vol {body.Volume:.0f} span {box.XLength:.1f}x{box.YLength:.1f}x{box.ZLength:.1f} "
        f"x {box.XMin:.1f}..{box.XMax:.1f} rest {rest:.1f} at68 {at_stop:.1f} "
        f"at58 {early:.1f} shell {shell_hit:.1f} arm {arm_hit:.1f}"
    )
    # The old copy reached x=37 and z=-95, the length of a forearm. A pad
    # that stays past x=80 and above z=-110 is a lug on the clevis.
    if box.XMin < 80 or box.ZMin < -110 or rest > 5 or at_stop < 8 or early > 8 or shell_hit > 1 or arm_hit > 1:
        raise SystemExit(detail)

    link_b = Part.makeCompound(others + [fore, body])
    if overlap(arm, link_b) > 1:
        raise SystemExit("arm hits the link")
    set_world(doc.getObject("GArmLinkR"), link_b)
    set_world(doc.getObject("GArmLinkL"), link_b.mirror(V(0, 0, 0), V(1, 0, 0)))
    for obj in doc.Objects:
        if hasattr(obj, "purgeTouched"):
            obj.purgeTouched()
    doc.purgeTouched()

    view = Gui.activeDocument().activeView()
    shown = {}
    for obj in doc.Objects:
        try:
            shown[obj.Name] = obj.ViewObject.Visibility
            obj.ViewObject.Visibility = obj.Name in (
                "GArmR", "GArmL", "GArmLinkR", "GArmLinkL", "ShellRightJ", "ShellLeftJ",
                "ShellAssembly",
            )
        except Exception:
            pass
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "one_forearm.png"), 1200, 900, "White")
    for obj in doc.Objects:
        if obj.Name in shown:
            try:
                obj.ViewObject.Visibility = shown[obj.Name]
            except Exception:
                pass
    if os.path.exists(SIDE):
        os.remove(SIDE)
    doc.saveAs(SIDE)
    print("sidecar", SIDE, flush=True)
    os._exit(0)


try:
    main()
except SystemExit as exc:
    open(os.path.join(OUT, "cut_error.txt"), "w").write(str(exc) + "\n")
    raise
except Exception:
    import traceback
    open(os.path.join(OUT, "cut_error.txt"), "w").write(traceback.format_exc())
    raise
