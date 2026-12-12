"""Install the two-axis elbow. Colors, the shell and the shields stay."""
import os
import re
import time
import traceback

import FreeCAD as App
import FreeCADGui as Gui
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look"
SIDE = os.path.join(OUT, "elbow_dof.FCStd")
LOG = os.path.join(OUT, "save_elbow.txt")
PURPLE = (153 / 255.0, 26 / 255.0, 230 / 255.0)
STEEL = (176 / 255.0, 184 / 255.0, 192 / 255.0)


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def set_world(obj, shape):
    placed = shape.copy()
    placed.Placement = obj.getGlobalPlacement().inverse() * placed.Placement
    obj.Shape = placed
    obj.purgeTouched()


def paint(view, rgb):
    view.ShapeColor = rgb
    try:
        view.LineColor = (0.1, 0.1, 0.1)
    except Exception:
        pass
    view.Transparency = 0
    materials = list(view.ShapeAppearance)
    if not materials:
        return
    material = materials[0]
    material.DiffuseColor = (rgb[0], rgb[1], rgb[2], 1.0)
    material.Transparency = 0.0
    view.ShapeAppearance = (material,)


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


def drop(doc, name):
    obj = doc.getObject(name)
    if obj is None:
        return
    for parent in list(obj.InList):
        if hasattr(parent, "removeObject"):
            parent.removeObject(obj)
    doc.removeObject(name)


def main():
    lines = []
    try:
        install(lines)
    except Exception:
        lines.append(traceback.format_exc())
        open(LOG, "w").write("\n".join(lines) + "\n")
        print("\n".join(lines), flush=True)
        os._exit(1)
    open(LOG, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines), flush=True)
    os._exit(0)


def install(lines):
    arm = Part.Shape()
    arm.read(os.path.join(OUT, "elbow_arm.brep"))
    link = Part.Shape()
    link.read(os.path.join(OUT, "elbow_link.brep"))
    rings = Part.Shape()
    rings.read(os.path.join(OUT, "elbow_rings.brep"))
    if not 9000 < arm.Volume < 11000:
        raise RuntimeError(f"arm volume {arm.Volume:.0f}")
    if len(rings.Solids) != 8:
        raise RuntimeError(f"rings {len(rings.Solids)}")
    if not any(solid.BoundBox.ZMin < -100 for solid in link.Solids):
        raise RuntimeError("forearm missing from the link")
    lines.append(f"arm {arm.Volume:.0f} link {link.Volume:.0f} rings {rings.Volume:.0f}")

    doc = App.openDocument(PATH)
    if doc.getObject("GHandMassR") is not None or doc.getObject("GCncShield2") is None:
        raise RuntimeError("the file is not the two-shield model")
    shell = doc.getObject("ShellRightJ")
    if shell.ViewObject.Transparency != 80:
        shell.ViewObject.Transparency = 80
    left_shell = doc.getObject("ShellLeftJ")
    if left_shell is not None and left_shell.ViewObject.Transparency != 80:
        left_shell.ViewObject.Transparency = 80

    set_world(doc.getObject("GArmR"), arm)
    set_world(doc.getObject("GArmL"), arm.mirror(V(0, 0, 0), V(1, 0, 0)))
    set_world(doc.getObject("GArmLinkR"), link)
    set_world(doc.getObject("GArmLinkL"), link.mirror(V(0, 0, 0), V(1, 0, 0)))
    for name in ("GHandClipR", "GHandClipL", "GHandGateR", "GHandGateL", "GBallRingR", "GBallRingL"):
        drop(doc, name)
    ring_r = doc.addObject("Part::Feature", "GBallRingR")
    ring_r.Shape = rings
    ring_l = doc.addObject("Part::Feature", "GBallRingL")
    ring_l.Shape = rings.mirror(V(0, 0, 0), V(1, 0, 0))
    note_arm = "Upper arm. Two 685 bearings carry the elbow pin."
    note_link = "Forearm, yoke and bevel. The elbow pitches and the hand yaws."
    note_ring = "Four 685 ball bearings, 5 x 11 x 5 mm."
    for obj, note in (
        (doc.getObject("GArmR"), note_arm),
        (doc.getObject("GArmL"), note_arm),
        (doc.getObject("GArmLinkR"), note_link),
        (doc.getObject("GArmLinkL"), note_link),
        (ring_r, note_ring),
        (ring_l, note_ring),
    ):
        obj.Label = note
    doc.recompute()
    Gui.updateGui()
    for obj in (doc.getObject("GArmR"), doc.getObject("GArmL"), doc.getObject("GArmLinkR"), doc.getObject("GArmLinkL")):
        paint(obj.ViewObject, PURPLE)
    paint(ring_r.ViewObject, STEEL)
    paint(ring_l.ViewObject, STEEL)

    shown = {}
    for obj in doc.Objects:
        try:
            shown[obj.Name] = obj.ViewObject.Visibility
        except Exception:
            pass
    window = Part.makeBox(48, 55, 70, V(76, -4, -95))
    mark_arm = doc.addObject("Part::Feature", "ElbowMarkArm")
    mark_arm.Shape = world(doc.getObject("GArmR")).common(window).fuse(
        world(doc.getObject("GArmLinkR")).common(window)
    )
    mark_ring = doc.addObject("Part::Feature", "ElbowMarkRing")
    mark_ring.Shape = world(ring_r).common(window)
    doc.recompute()
    Gui.updateGui()
    paint(mark_arm.ViewObject, PURPLE)
    paint(mark_ring.ViewObject, STEEL)
    view = Gui.activeDocument().activeView()
    for obj in doc.Objects:
        try:
            obj.ViewObject.Visibility = obj.Name in ("ElbowMarkArm", "ElbowMarkRing")
        except Exception:
            pass
    view.viewAxonometric()
    frame(view)
    view.saveImage(os.path.join(OUT, "elbow_dof.png"), 1100, 900, "White")
    drop(doc, "ElbowMarkArm")
    drop(doc, "ElbowMarkRing")
    for obj in doc.Objects:
        if obj.Name in shown:
            try:
                obj.ViewObject.Visibility = shown[obj.Name]
            except Exception:
                pass
    for obj in (ring_r, ring_l, doc.getObject("GArmR"), doc.getObject("GArmL"), doc.getObject("GArmLinkR"), doc.getObject("GArmLinkL")):
        obj.ViewObject.Visibility = True
    shell.ViewObject.Visibility = True
    shell.ViewObject.Transparency = 80
    if os.path.exists(SIDE):
        os.remove(SIDE)
    doc.saveAs(SIDE)
    lines.append(f"saved {SIDE}")


main()
