"""Replace the open cable spools with enclosed U housings.

Each thick leg holds one metre of the 2.6 mm stepper bundle. The shell,
caps and CNC shields are not cut. Run from FreeCADCmd; it saves a side
file and does not recompute.
"""
import sys
sys.path.insert(0, "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm")

import FreeCAD as App
import Part
from coil_shape import bundle_length, main_coil, side_coil

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
GEOM = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/coils-nongui.FCStd"
DENS = 0.85e-6


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def set_world(obj, shape):
    placed = shape.copy()
    placed.Placement = obj.getGlobalPlacement().inverse() * placed.Placement
    obj.Shape = placed
    obj.purgeTouched()


def com_of(shape):
    solids = shape.Solids if shape.Solids else [shape]
    vol = sum(s.Volume for s in solids)
    center = sum((s.CenterOfMass * s.Volume for s in solids), V()) * (1.0 / vol)
    return center, vol


def separated(a, b):
    ba, bb = a.BoundBox, b.BoundBox
    return (
        ba.XMax < bb.XMin - 0.05 or ba.XMin > bb.XMax + 0.05
        or ba.YMax < bb.YMin - 0.05 or ba.YMin > bb.YMax + 0.05
        or ba.ZMax < bb.ZMin - 0.05 or ba.ZMin > bb.ZMax + 0.05
    )


def overlap(shape, other):
    if other is None or separated(shape, other):
        return 0.0
    return shape.common(other).Volume


def main():
    length, layers, radii = bundle_length()
    print(f"capacity {length:.0f} mm over {layers} layers", flush=True)
    if length < 1000:
        raise SystemExit("coil does not hold 1 m")
    right, _ = side_coil(1)
    left, _ = side_coil(-1)
    center, _ = main_coil()
    coils = right.fuse(left).fuse(center)
    print(f"coils {coils.Volume:.0f} solids {len(coils.Solids)} valid {coils.isValid()}", flush=True)

    doc = App.openDocument(PATH)
    problems = []
    names = [
        "ShellRightJ", "ShellLeftJ", "CapR", "CapL", "GArmSweep",
        "GElbowR", "GElbowL", "GCncShield1", "GCncShield2", "GBoard_stepdown",
        "MainMotor", "BatteryCase", "GArmSaddle", "SideMotorR", "SideMotorL",
    ]
    shapes = {}
    for name in names:
        obj = doc.getObject(name)
        shapes[name] = world(obj) if obj is not None and hasattr(obj, "Shape") and not obj.Shape.isNull() else None
    frame = world(doc.getObject("PendulumFrame"))
    ribs = world(doc.getObject("GCableRibs"))
    print("checking clearances", flush=True)
    for name, shape in shapes.items():
        if shape is None:
            continue
        hit = overlap(coils, shape)
        limit = 0.5
        print(f"  {name} {hit:.1f}", flush=True)
        if hit > limit:
            problems.append(f"{name} {hit:.0f}")
    for name in ("GCncShield1", "GCncShield2"):
        box = shapes[name].BoundBox
        if abs(shapes[name].Volume - 13659.8) > 1 or abs(box.XLength - 66) > 0.1:
            problems.append(f"{name} changed")

    if problems:
        print("STOP", "; ".join(problems), flush=True)
        return

    print("cutting the open spools out of the frame", flush=True)
    bare = frame.cut(ribs)
    print(f"bare {bare.Volume:.0f} solids {len(bare.Solids)} valid {bare.isValid()}", flush=True)
    if (not bare.isValid()) or len(bare.Solids) != 1:
        print("STOP frame cut did not stay one solid", flush=True)
        return
    seated = overlap(coils, bare)
    print(f"coil seated in frame {seated:.0f}", flush=True)
    if seated < 80:
        print("STOP coils do not land on the frame", flush=True)
        return
    print("fusing the housings", flush=True)
    built = bare.fuse(coils)
    print(f"frame {frame.Volume:.0f}->{built.Volume:.0f} solids {len(built.Solids)} valid {built.isValid()}", flush=True)
    if (not built.isValid()) or len(built.Solids) != 1:
        print("STOP fused frame is not one solid", flush=True)
        return

    old_c, old_v = com_of(frame)
    new_c, new_v = com_of(built)
    dy = DENS * (new_v * new_c.y - old_v * old_c.y)
    dz = DENS * (new_v * new_c.z - old_v * old_c.z)
    print(f"frame moment change y {dy:+.3f} z {dz:+.3f} kg*mm", flush=True)

    set_world(doc.getObject("PendulumFrame"), built)
    set_world(doc.getObject("GCableRibs"), coils)
    doc.getObject("GCableRibs").Label = (
        "Three enclosed U housings. The thick leg holds 1 m of stepper cable"
    )
    doc.getObject("PendulumFrame").purgeTouched()
    doc.purgeTouched()
    doc.saveAs(GEOM)
    print("SAVED", GEOM, flush=True)


main()
