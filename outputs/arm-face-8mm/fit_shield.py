"""Replace the 66 x 24 shields with the v2 CNC shield: 69 x 54 x 9.8."""
import os

import FreeCAD as App
import Part

V = App.Vector
PATH = "/home/cybersaemi/projects/RemoteControlledBall/Ball_v8_practical_elbows.FCStd"
OUT = "/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/shield.FCStd"

# Ball v2, GBoard_cnc: 69 x 54 PCB, 1.6 mm thick, components 8.2 mm
# proud and 1.3 mm clear of the long edges. Total height 9.8 mm.
LEN, WID, PCB, COMP, KO = 69.0, 54.0, 1.6, 8.2, 1.3


def world(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
    return shape


def set_world(obj, shape):
    placed = shape.copy()
    placed.Placement = obj.getGlobalPlacement().inverse() * placed.Placement
    obj.Shape = placed
    obj.purgeTouched()


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def overlap(a, b):
    if a.Volume < 1 or b.Volume < 1:
        return 0.0
    return a.common(b).Volume


def main():
    doc = App.openDocument(PATH)
    old = world(doc.getObject("GCncShield1")).fuse(world(doc.getObject("GCncShield2")))
    z0 = old.BoundBox.ZMin
    y0, y1 = -32.0, 22.0
    x0, x1 = -LEN / 2.0, LEN / 2.0
    slab = box(x0, x1, y0, y1, z0, z0 + PCB)
    comp = box(x0, x1, y0 + KO, y1 - KO, z0 + PCB, z0 + PCB + COMP)
    board = slab.fuse(comp)
    boxb = board.BoundBox
    print(
        f"board {boxb.XLength:.2f} x {boxb.YLength:.2f} x {boxb.ZLength:.2f} "
        f"vol {board.Volume:.1f}",
        flush=True,
    )
    if abs(board.Volume - 35043.72) > 1 or abs(boxb.XLength - 69) > 0.05 or abs(boxb.YLength - 54) > 0.05 or abs(boxb.ZLength - 9.8) > 0.05:
        raise SystemExit("board is not the v2 size")
    names = (
        "PendulumFrame", "ShellRightJ", "ShellLeftJ", "MainMotor", "WSMotor",
        "SideMotorR", "SideMotorL", "Battery", "GBoard_steck", "GBoard_stepdown",
        "GElbowR", "GElbowL", "GCoins", "CapR", "CapL",
    )
    for name in names:
        obj = doc.getObject(name)
        if obj is None:
            continue
        hit = overlap(board, world(obj))
        old_hit = overlap(old, world(obj))
        if hit > 0.5 or old_hit > 0.5:
            print(f"  {name} now {hit:.1f}  was {old_hit:.1f}", flush=True)
    # Report only. The GUI step saves, so colours stay.
    board.exportBrep("/home/cybersaemi/projects/RemoteControlledBall/outputs/arm-face-8mm/look/cnc_shield.brep")
    print("brep", flush=True)


main()
