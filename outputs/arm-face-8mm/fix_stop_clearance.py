"""Cut the hand-stop bridge clear of the upper arm. One-shot repair.

clip_arms.py already saved the clips. The stop was added after that
clearance check, and its bridge clips the upper arm by about 18 mm3.
This only opens the saved file, trims that bridge, and saves if the hand
still meets the stop at 68 deg and misses it when straight.
"""
import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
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


def overlap(a, b):
    if a is None or b is None or a.Volume < 1 or b.Volume < 1:
        return 0.0
    return a.common(b).Volume


def spun(shape, deg):
    s = shape.copy()
    s.rotate(HINGE, V(0, 1, 0), deg)
    return s


def solids(shape):
    return [s for s in shape.Solids if s.isValid() and s.Volume > 1.0]


def main():
    doc = App.openDocument(PATH)
    if doc.getObject("GHandGateR") is None:
        print("clips missing, not repairing", flush=True)
        App.closeDocument(doc.Name)
        return
    arm = world(doc.getObject("GArmR"))
    link = world(doc.getObject("GArmLinkR"))
    shell = world(doc.getObject("ShellRightJ"))
    fore = None
    pieces = []
    for solid in solids(link):
        hit = overlap(solid, arm)
        print(f"  solid {solid.Volume:.0f} vs arm {hit:.1f}", flush=True)
        if solid.BoundBox.ZMin < -100:
            fore = solid
        if hit > 0.5:
            trimmed = solid.cut(arm)
            kept = solids(trimmed)
            print(f"    trimmed to {len(kept)} solids", flush=True)
            pieces.extend(kept)
        else:
            pieces.append(solid)
    if fore is None:
        print("no forearm", flush=True)
        App.closeDocument(doc.Name)
        return
    link_b = Part.makeCompound(pieces)
    rest = overlap(fore, link_b)
    # The forearm is inside the compound, so overlap with the whole link
    # includes itself. Compare the forearm only with the other pieces.
    others = [p for p in pieces if p is not fore and overlap(p, fore) < p.Volume * 0.5]
    rest = sum(overlap(fore, p) for p in others)
    at_stop = sum(overlap(spun(fore, 68), p) for p in others)
    early = sum(overlap(spun(fore, 58), p) for p in others)
    shell_hit = sum(overlap(p, shell) for p in others)
    print(f"rest {rest:.1f}  at 68 {at_stop:.1f}  at 58 {early:.1f}  shell {shell_hit:.1f}", flush=True)
    arm_hit = overlap(arm, link_b)
    print(f"arm vs link {arm_hit:.1f}", flush=True)
    ok = arm_hit < 1 and rest < 5 and at_stop > 8 and early < 8 and shell_hit < 1
    if not ok:
        print("NOT SAVED", flush=True)
        App.closeDocument(doc.Name)
        return
    set_world(doc.getObject("GArmLinkR"), link_b)
    set_world(doc.getObject("GArmLinkL"), link_b.mirror(V(0, 0, 0), V(1, 0, 0)))
    for obj in doc.Objects:
        if hasattr(obj, "purgeTouched"):
            obj.purgeTouched()
    doc.purgeTouched()
    doc.saveAs(PATH)
    print("SAVED", flush=True)
    App.closeDocument(doc.Name)


main()
