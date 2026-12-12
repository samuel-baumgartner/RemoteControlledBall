import sys, math
sys.path.append("/app/freecad/Mod/PartDesign"); sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, Mesh, MeshPart, InvoluteGearFeature, ballgen3 as bg
V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "_v3_work.FCStd"); P = d.getObject("Params"); g = d.getObject
o = open(ROOT + "_out.txt", "w")
def w(s): o.write(s + "\n"); o.flush()
def rc():
    for ob in d.Objects:
        if hasattr(ob, "Kind"): ob.touch()
    d.recompute()
def ovl(a, b):
    A, B = g(a).Shape, g(b).Shape
    return A.common(B).Volume if A.BoundBox.intersect(B.BoundBox) else 0.0
P.shift = P.shift_max.Value; rc()
w(f"shift max: striker x holderA {ovl('GStriker','GSwitchHolderA'):.3f}, striker x switchA {ovl('GStriker','GSwitchA'):.3f} (plunger pressed)")
P.shift = 0; rc()
F = g("PendulumFrame").Shape
w(f"frame valid {F.isValid()} solids {len(F.Solids)} vol {F.Volume:.0f}")
for n in ("GBoard_steck", "GFree_steck", "GBoard_cnc", "GBoard_stepdown", "CapR", "CapL", "BatteryCase", "MainGear", "WSGearPrint", "GSwitchHolderA", "GSwitchHolderB"):
    w(f"  {n} x frame {ovl(n, 'PendulumFrame'):.3f}, dist {g(n).Shape.distToShape(F)[0]:.2f}")
pp = bg.P(P)
def maxr(s):
    m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.1)
    return max((math.sqrt(p.x * p.x + p.y * p.y + p.z * p.z), round(p.x, 1), round(p.y, 1), round(p.z, 1)) for p in m.Points)
w(f"ESP free space max r {maxr(g('GFree_steck').Shape)} (limit {P.inner_ball_radius.Value - P.rotation_gap.Value})")
# trench opening
bgm = bg.button_geom(pp)
zm = (bgm["z0"] + bgm["sb"]) / 2 + 0.6
above = Part.makeBox(4, bgm["yf"] - (bgm["y_col"] - 1), 1.6, V(bgm["xo"] + 0.05, bgm["y_col"] - 1, zm - 0.8))
w(f"out-run trench: xo {bgm['xo']:.2f}, y {bgm['y_col']-1:.1f}..{bgm['yf']:.1f}, zm {zm:.2f}; frame material right above the opening {F.common(above).Volume:.2f} mm3 (box vol {above.Volume:.1f})")
# clip arm flex room: anything within 1.2 mm outside the skirt under the arms
R = P.side_holder_radius.Value; ro = R + P.clip_fit.Value + P.clip_thickness.Value; he = bg.holder_end(pp)
for sx in (1, -1):
    for a0, a1 in bg.CLIP_SEGMENTS:
        zone = bg.sector(ro, ro + 1.2, a0, a1, he - P.clip_length.Value - 0.5, he)
        if sx < 0: zone = zone.mirror(V(0, 0, 0), V(1, 0, 0))
        w(f"  clip {sx:+d} {a0}-{a1}: frame in arm flex zone {F.common(zone).Volume:.3f}")
w(f"cap R to bearing {g('CapR').Shape.distToShape(g('PoleBearingR').Shape)[0]:.2f}, ext to bearing {g('GSideExtR').Shape.distToShape(g('PoleBearingR').Shape)[0]:.2f}, cap to shell {g('CapR').Shape.distToShape(g('ShellRightJ').Shape)[0]:.2f}")
w(f"WS gear to frame (rack) dist {g('WSGearPrint').Shape.distToShape(F)[0]:.3f}")
# x-up overhangs of the frame: v3 vs v2
def overhang(mesh, up):
    m = mesh.copy(); m.transform(App.Placement(V(), App.Rotation(up, V(0, 0, 1))).toMatrix())
    zmin = m.BoundBox.ZMin; tot = 0.0; reg = {}
    for fc in m.Facets:
        if fc.Normal.z < -0.72 and min(q[2] for q in fc.Points) > zmin + 0.3:
            tot += fc.Area
    return tot
m3 = MeshPart.meshFromShape(Shape=F, LinearDeflection=0.05, AngularDeflection=0.2, Relative=False)
m2 = Mesh.Mesh(ROOT + "print_v2/pendulum_frame.stl")
w(f"frame x-up overhang area (faces >44 deg past vertical, off the bed): v3 {overhang(m3, V(1,0,0)):.0f} mm2, v2 {overhang(m2, V(1,0,0)):.0f} mm2")
# overhangs inside the switch wire route region
y0r, y1r = bgm["y_col"] - 2, bgm["y2"] + 1
box_r = Part.makeBox(130, y1r - y0r, (bgm["sb"] + 6) - (bg.endstop_geom(pp)[1] - 2), V(-65, y0r, bg.endstop_geom(pp)[1] - 2))
def region_overhang(shape):
    s = shape.common(box_r)
    m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.05, AngularDeflection=0.2, Relative=False)
    tot = 0.0; spots = []
    for fc in m.Facets:
        if fc.Normal.x < -0.72:
            c = [sum(q[i] for q in fc.Points) / 3 for i in range(3)]
            if c[0] > box_r.BoundBox.XMin + 0.5:
                tot += fc.Area; spots.append(c)
    return tot, spots
t3, sp3 = region_overhang(F)
w(f"switch-wire route region: down-facing area v3 {t3:.1f} mm2")
import collections
cl = collections.Counter((round(c[0] / 5) * 5, round(c[1] / 5) * 5, round(c[2] / 5) * 5) for c in sp3)
w("  clusters (x,y,z ~5mm): " + str(cl.most_common(12)))
# mass / COM estimate
rho = 1.27e-3
infl = 0.55
parts_pr = {"PendulumFrame": None, "BatteryCase": None, "CapR": None, "CapL": None, "MainGear": None, "WSGearPrint": None,
            "GSideExtR": None, "GSideExtL": None, "GSwitchHolderA": None, "GSwitchHolderB": None, "GStriker": None}
M = 0.0; Mz = 0.0; rows = []
for n in parts_pr:
    s = g(n).Shape; m = s.Volume * rho * infl; c = s.CenterOfMass if hasattr(s, "CenterOfMass") else s.Solids[0].CenterOfMass
    M += m; Mz += m * c.z; rows.append((n, m, c.z))
def comp(n, mass):
    global M, Mz
    s = g(n).Shape; c = s.BoundBox.Center if not hasattr(s, "CenterOfMass") else s.CenterOfMass
    M += mass; Mz += mass * c.z; rows.append((n, mass, c.z))
for n, mass in (("SideMotorR", 280), ("SideMotorL", 280), ("MainMotor", 280), ("WSMotor", 280), ("Battery", 80), ("GCoins", 13.2 * 2 * P.coin_layers),
                ("GBoard_cnc", 40), ("GBoard_stepdown", 15), ("GBoard_steck", 10)):
    comp(n, mass)
w("mass rows: " + "; ".join(f"{n} {m:.0f} g @ z {z:.1f}" for n, m, z in rows))
w(f"pendulum total {M:.0f} g, COM z {Mz / M:.2f} mm (infill factor {infl})")
o.close()
