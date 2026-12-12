import sys, math
sys.path.append("/app/freecad/Mod/PartDesign"); sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, Mesh, MeshPart, InvoluteGearFeature
import ballgen3 as bg3, ballgen2 as bg2
V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
o = open(ROOT + "_out.txt", "w")
def w(s): o.write(s + "\n"); o.flush()
def groove_overhang(F, cutter):
    m = MeshPart.meshFromShape(Shape=F, LinearDeflection=0.03, AngularDeflection=0.15, Relative=False)
    tot = 0.0; pts = []
    for fc in m.Facets:
        if fc.Normal.x < -0.72:
            c = V(*[sum(q[i] for q in fc.Points) / 3 for i in range(3)])
            if cutter.isInside(c, 0.05, True):
                tot += fc.Area; pts.append(c)
    return tot, pts
def cz(s):
    if hasattr(s, "CenterOfMass"): return s.CenterOfMass.z
    return sum(x.Volume * x.CenterOfMass.z for x in s.Solids) / sum(x.Volume for x in s.Solids)
def com(d, coins):
    g = d.getObject; rho, infl = 1.27e-3, 0.55
    M = Mz = 0.0
    for n in ("PendulumFrame", "BatteryCase", "CapR", "CapL", "MainGear", "WSGearPrint", "GSideExtR", "GSideExtL", "GSwitchHolderA", "GSwitchHolderB", "GStriker", "GFree_steck"):
        ob = g(n)
        if ob is None: continue
        if n == "GFree_steck" and getattr(ob, "Kind", "") != "EspAdapter": continue
        s = ob.Shape; m = s.Volume * rho * infl; M += m; Mz += m * cz(s)
    for n, mass in (("SideMotorR", 280), ("SideMotorL", 280), ("MainMotor", 280), ("WSMotor", 280), ("Battery", 80),
                    ("GBoard_cnc", 40), ("GBoard_stepdown", 15), ("GBoard_steck", 10)) + ((("GCoins", coins),) if coins else ()):
        s = g(n).Shape; M += mass; Mz += mass * cz(s)
    return M, Mz / M
res = {}
for tag, fn, bg in (("v2", "Ball_ringgear_v2.FCStd", bg2), ("v3", "_v3_work.FCStd", bg3)):
    d = App.openDocument(ROOT + fn); P = d.getObject("Params")
    pp = bg.P(P)
    F = d.getObject("PendulumFrame").Shape
    cut = bg.button_grooves(pp)
    t, pts = groove_overhang(F, cut)
    xs = sorted(set(round(c.x) for c in pts))
    w(f"{tag}: switch-wire groove faces looking down in x-up print: {t:.1f} mm2 over {len(pts)} facets; x spots {xs[:40]}")
    M, z = com(d, 13.2 * 2 * P.coin_layers if "coin_layers" in P.PropertiesList else 0)
    w(f"{tag}: pendulum mass ~{M:.0f} g, COM z {z:.2f} mm")
    if tag == "v3":
        bgm = bg.button_geom(pp)
        zm = (bgm["z0"] + bgm["sb"]) / 2 + 0.6
        above = Part.makeBox(4, bgm["yf"] - (bgm["y_col"] - 1), 1.6, V(bgm["xo"] + 0.05, bgm["y_col"] - 1, zm - 0.8))
        c = F.common(above)
        w(f"material over trench: {c.Volume:.2f} bb {c.BoundBox if c.Volume > 0 else '-'}")
    App.closeDocument(d.Name)
o.close()
