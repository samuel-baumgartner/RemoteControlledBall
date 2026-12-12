import json
import sys

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/projects/RemoteControlledBall/CAD/generator")
import FreeCAD as App
import Part
import InvoluteGearFeature
import ballgen3 as bg

V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
cfg = json.load(open(ROOT + "_upd.json"))
d = App.openDocument(ROOT + "Ball_ringgear_v3.FCStd")
g = d.getObject
P = g("Params")
out = open(ROOT + "_out.txt", "w")


def w(s):
    out.write(s + "\n")
    out.flush()


def down_area(shape, box, lim=-0.7072):
    """Facet area facing down more than 45 deg in the x-up print, inside box."""
    v, f = shape.tessellate(0.05)
    a = 0.0
    for i, j, k in f:
        p0, p1, p2 = v[i], v[j], v[k]
        c = (p0 + p1 + p2) * (1 / 3.0)
        if not box.isInside(c):
            continue
        nrm = (p1 - p0).cross(p2 - p0)
        L = nrm.Length
        if L > 1e-12 and nrm.x / L < lim:
            a += L / 2
    return a


route_box = App.BoundBox(-36, -56, -78, 36, -18, -30)
if cfg.get("before", True):
    w(f"before: frame down-facing area in route box {down_area(g('PendulumFrame').Shape, route_box):.1f} mm2")

for k, v in cfg.get("params", {}).items():
    setattr(P, k, v)
for o in d.Objects:
    if hasattr(o, "Kind"):
        o.touch()
d.recompute()
bad = [(x.Name, x.State) for x in d.Objects if "Invalid" in x.State or "Error" in x.State]
w(f"invalid {bad}")
F = g("PendulumFrame").Shape
w(f"frame valid {F.isValid()} solids {len(F.Solids)} vol {F.Volume:.0f}")
w(f"after: frame down-facing area in route box {down_area(F, route_box):.1f} mm2")

p = bg.P(P)
for k in ("stepdown", "cnc"):
    b = bg.board(p, k)
    u0, u1, v0, v1 = bg.ends(b)
    n0, n1 = bg.pcb_n(p, b)
    slab = bg.placed(bg.box(-130, u1, v0, v1, n0, n1), b["th"])
    c = slab.common(F)
    w(f"{k} PCB slide path x frame: {c.Volume:.2f}")
    for s in c.Solids:
        w(f"   piece {s.Volume:.2f} {s.BoundBox}")
    ntop = b["d0"] + p.tray_ledge + b["T"]
    comp = bg.placed(bg.box(-130, u0, v0 + p.board_edge_keepout, v1 - p.board_edge_keepout, n1, ntop), b["th"])
    w(f"{k} component block slide path x frame: {comp.common(F).Volume:.2f}")

fixed = ["GBoard_cnc", "GBoard_steck", "GBoard_stepdown", "GFree_cnc", "GFree_steck", "GFree_stepdown", "GSwitchA",
         "GSwitchB", "GSwitchHolderA", "GSwitchHolderB", "BatteryCase", "GXT60", "GCoins", "MainMotor", "SideMotorR",
         "SideMotorL", "WSMotor", "CapR", "CapL"]
for n in fixed:
    o = g(n)
    if not o:
        continue
    v = o.Shape.common(F).Volume
    if v > 0.01:
        w(f"frame x {n}: {v:.2f} {o.Shape.common(F).BoundBox}")
cl = bg.button_clips(p)
w(f"clips bb {cl.BoundBox}")
for n in ("BatteryCase", "GSwitchHolderA", "GSwitchHolderB", "GSwitchA", "GSwitchB"):
    o = g(n)
    if o:
        v = o.Shape.common(cl).Volume
        if v > 0.01:
            w(f"clips x {n}: {v:.2f}")
for sh in (-p.shift_max, 0.0, p.shift_max):
    P.shift = sh
    c = bg.case_outer(p)
    v = c.common(cl).Volume
    w(f"carriage outer at shift {sh:+.1f} x clips: {v:.2f}")
for sh in cfg.get("carriage_shifts", []):
    P.shift = sh
    body = bg.case_outer(p).cut(bg.case_cavity(p))
    c = body.common(F)
    w(f"carriage body at shift {sh:+.1f} x frame: {c.Volume:.2f} {c.BoundBox if c.Volume > 0.01 else ''}")
P.shift = 0.0
if cfg.get("save", False):
    d.recompute()
    d.save()
    w("saved")
out.close()
