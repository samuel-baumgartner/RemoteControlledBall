"""Clear the real intersections in Ball_v8 and rebuild the frame booleans.

The right lid loses the corner that sits in the main motor and the main pinion.
The ESP (GBoard_steck) moves 1.1 mm away from the left side motor; the left lid and the
saddle are cut back around it. The cable winder and the CNC-board edge relief are cut
out of the frame parts that occupy the board.
"""
import sys

sys.path.insert(0, "/home/cybersaemi/projects/RemoteControlledBall/CAD/generator")
import FreeCAD as App
import ballgen6 as bg

PATH = "/home/cybersaemi/projects/RemoteControlledBall/CAD/Ball_v8.FCStd"
d = App.openDocument(PATH)
p = bg.P(d.getObject("Params"))
V = App.Vector
GAP_ESP = 0.8
ESP_SHIFT = -1.1  # -y, away from the side motor face


def vol(a, b):
    if a is None or b is None or not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    try:
        return a.common(b).Volume
    except Exception as e:
        print(f"common failed {e}", flush=True)
        return -1.0


def grow(bb, g):
    return bg.box(bb.XMin - g, bb.XMax + g, bb.YMin - g, bb.YMax + g, bb.ZMin - g, bb.ZMax + g)


def put(obj, shape):
    obj.Shape = shape
    print(f"set {obj.Name} vol {shape.Volume:.1f} solids {len(shape.Solids)} valid {shape.isValid()}", flush=True)


lid_r = d.getObject("GArmLidR")
cut = bg.main_drive_clearance(p)
put(lid_r, lid_r.Shape.cut(cut))

esp = d.getObject("GBoard_steck")
motor_l = d.getObject("SideMotorL").Shape
trays = d.getObject("GElectronicsTrays")
shell = d.getObject("ShellLeftJ").Shape
trial = esp.Shape.copy()
trial.translate(V(0, ESP_SHIFT, 0))
far = max(v.Point.Length for v in trial.Vertexes)
inner = p.inner_ball_radius - p.rotation_gap
print(f"esp shift {ESP_SHIFT} motor {vol(trial, motor_l):.2f} trays {vol(trial, trays.Shape):.1f} "
      f"shell {vol(trial, shell):.1f} farthest {far:.1f} inner {inner:.1f}", flush=True)
if far > inner - 0.5 or vol(trial, shell) > 0.05:
    raise SystemExit("ESP move leaves the shell")
esp.Placement.Base = esp.Placement.Base + V(0, ESP_SHIFT, 0)
d.recompute()
esp_bb = esp.Shape.BoundBox
print(f"esp now y {esp_bb.YMin:.2f}..{esp_bb.YMax:.2f}", flush=True)

pocket = grow(esp_bb, GAP_ESP)
put(d.getObject("GArmLidL"), d.getObject("GArmLidL").Shape.cut(pocket))
put(d.getObject("GArmSaddle"), d.getObject("GArmSaddle").Shape.cut(pocket))
# The mount is printed with the trays. Relieve only the new overlap, with the same gap.
hit = trays.Shape.common(pocket)
if hit.Volume > 0.05:
    put(trays, trays.Shape.cut(grow(hit.BoundBox, 0.2)))

cnc = d.getObject("GBoard_cnc").Shape
ribs = d.getObject("GCableRibs")
rib_hit = ribs.Shape.common(cnc)
print(f"rib x cnc {rib_hit.Volume:.1f}", flush=True)
if rib_hit.Volume > 0.05:
    put(ribs, ribs.Shape.cut(grow(rib_hit.BoundBox, 0.8)))

for name in ("GElectronicsTrays", "MainHolderBox"):
    obj = d.getObject(name)
    hit = obj.Shape.common(cnc)
    print(f"{name} x cnc {hit.Volume:.1f}", flush=True)
    if hit.Volume > 0.05:
        put(obj, obj.Shape.cut(grow(hit.BoundBox, 0.4)))

for name in ("PendulumSolids", "PendulumFrameCut", "PendulumTrimmed", "PendulumFrame"):
    d.getObject(name).touch()
d.recompute()
bad = [o.Name for o in d.Objects if "Invalid" in o.State or "Error" in o.State]
print("invalid", bad, flush=True)

frame = d.getObject("PendulumFrame").Shape
checks = [
    ("GArmLidR", "MainGear"), ("GArmLidR", "MainMotor"), ("GArmLidL", "GBoard_steck"),
    ("GArmSaddle", "GBoard_steck"), ("SideMotorL", "GBoard_steck"),
    ("GCableRibs", "GBoard_cnc"), ("GElectronicsTrays", "GBoard_cnc"),
    ("MainHolderBox", "GBoard_cnc"), ("PendulumFrame", "GBoard_cnc"),
    ("PendulumFrame", "GBoard_steck"), ("GArmLidR", "PendulumFrame"),
    ("GArmLidL", "PendulumFrame"),
]
for a, b in checks:
    sa, sb = d.getObject(a).Shape, d.getObject(b).Shape
    v = vol(sa, sb)
    gap = None
    if v < 0.05 and sa.BoundBox.intersect(sb.BoundBox):
        try:
            gap = sa.distToShape(sb)[0]
        except Exception:
            gap = -1
    print(f"CHECK {a} x {b} = {v:.2f}" + (f"  gap {gap:.2f}" if gap is not None else ""), flush=True)

d.save()
print("saved", flush=True)
