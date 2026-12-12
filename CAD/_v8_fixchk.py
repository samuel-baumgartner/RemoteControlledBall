"""Test a main-motor/pinion clearance cut on the right lid, and see what the board overlaps actually are."""
import math
import sys

sys.path.insert(0, "/home/cybersaemi/projects/RemoteControlledBall/CAD/generator")
import FreeCAD as App
import Part
import ballgen6 as bg

PATH = "/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v8.FCStd"
d = App.openDocument(PATH)
P = d.getObject("Params")
p = bg.P(P)
V = App.Vector


def vol(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    return a.common(b).Volume


def cutter(gap=0.8):
    R = p.main_motor_radius
    h = 21.15 + gap
    x1 = p.main_motor_front_x + gap
    x0 = p.main_motor_front_x - p.motor_length - gap
    body = bg.box(x0, x1, -R - h, -R + h, -h, h)
    r = p.module_size * (p.pinion_teeth / 2.0 + 1.0) + gap
    gx0 = p.ring_x - gap
    gx1 = p.ring_x + p.ring_width + gap
    teeth = Part.makeCylinder(r, gx1 - gx0, V(gx0, -R, 0), V(1, 0, 0))
    return bg.rx(bg.fuse([body, teeth]), p.main_tilt)


lid = d.getObject("GArmLidR").Shape
motor = d.getObject("MainMotor").Shape
gear = d.getObject("MainGear").Shape
cut = cutter()
print(f"before lid x gear {vol(lid, gear):.2f}  lid x motor {vol(lid, motor):.2f}", flush=True)
print(f"cutter covers gear overlap {vol(lid.common(gear), cut):.2f} of {vol(lid, gear):.2f}", flush=True)
print(f"cutter covers motor overlap {vol(lid.common(motor), cut):.2f} of {vol(lid, motor):.2f}", flush=True)
new = lid.cut(cut)
print(f"after lid x gear {vol(new, gear):.2f}  lid x motor {vol(new, motor):.2f}  "
      f"solids {len(new.Solids)} vol {new.Volume:.1f} (was {lid.Volume:.1f})", flush=True)
bb = new.BoundBox
print(f"after lid bb y {bb.YMin:.2f}..{bb.YMax:.2f} z {bb.ZMin:.2f}..{bb.ZMax:.2f}", flush=True)

# Which frame piece hits each board?
for part in ("GArmSaddle", "GElectronicsTrays", "GCableRibs", "MainHolderBox", "HolderCylL", "HolderCylR"):
    ps = d.getObject(part).Shape
    for board in ("GBoard_cnc", "GBoard_steck"):
        v = vol(ps, d.getObject(board).Shape)
        if v > 0.05:
            c = ps.common(d.getObject(board).Shape)
            b = c.BoundBox
            print(f"{part} x {board} = {v:.1f}  x {b.XMin:.1f}..{b.XMax:.1f} "
                  f"y {b.YMin:.1f}..{b.YMax:.1f} z {b.ZMin:.1f}..{b.ZMax:.1f}", flush=True)

# How the steck board moves when steck_d grows.
base = bg.board_box(p, "steck")
print(f"regen steck bb y {base.BoundBox.YMin:.2f}..{base.BoundBox.YMax:.2f} "
      f"stored y {d.getObject('GBoard_steck').Shape.BoundBox.YMin:.2f}.."
      f"{d.getObject('GBoard_steck').Shape.BoundBox.YMax:.2f} "
      f"vol regen {base.Volume:.0f} stored {d.getObject('GBoard_steck').Shape.Volume:.0f}", flush=True)


class Q:
    def __init__(self, inner, **kw):
        self._i = inner
        self._k = kw

    def __getattr__(self, k):
        if k in self._k:
            return self._k[k]
        return getattr(self._i, k)


moved = bg.board_box(Q(p, steck_d=p.steck_d + 1.0), "steck")
print(f"d+1 ymax {moved.BoundBox.YMax:.2f} (delta {moved.BoundBox.YMax - base.BoundBox.YMax:.2f})", flush=True)
print(f"inner R {p.inner_ball_radius:.2f} outer {p.outer_ball_radius:.2f}", flush=True)
print(f"keepout {p.board_edge_keepout} groove_fit {p.pcb_groove_fit} tray_wall {p.tray_wall}", flush=True)

# Room inside the shell at the steck board's outer corners.
shell_r = p.inner_ball_radius - p.rotation_gap
for label, sh in (("now", base), ("plus4", bg.board_box(Q(p, steck_d=p.steck_d + 4.2), "steck"))):
    far = max(v.Point.Length for v in sh.Vertexes)
    print(f"steck {label} farthest vertex {far:.2f}  shell inner {shell_r:.2f}  margin {shell_r - far:.2f}", flush=True)

# WS gear overlap: shaft-sized or a face.
wsg = d.getObject("WSGearPrint").Shape
wsm = d.getObject("WSMotor").Shape
c = wsg.common(wsm)
print(f"ws common com {c.CenterOfMass} vol {c.Volume:.2f}", flush=True)
bc = d.getObject("BatteryCase").Shape.common(wsm)
print(f"case x motor dz {bc.BoundBox.ZLength:.3f} vol {bc.Volume:.2f}", flush=True)
print("done", flush=True)
