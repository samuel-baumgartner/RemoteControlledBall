import sys, math
sys.path.append("/app/freecad/Mod/PartDesign"); sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, Mesh, MeshPart, InvoluteGearFeature, ballgen3 as bg
V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_ringgear_v3.FCStd"); P = d.getObject("Params"); g = d.getObject
o = open(ROOT + "_out.txt", "w")
def w(s): o.write(str(s) + "\n"); o.flush()
def rec():
    for ob in d.Objects:
        if hasattr(ob, "Kind"): ob.touch()
    for n in ("HalfBoxR", "HalfBoxL"):
        if g(n): g(n).touch()
    d.recompute()
loose = ["BatteryCase", "WSMotor", "GXT60", "GBoard_cnc", "GBoard_steck", "GBoard_stepdown", "GFree_cnc", "GFree_steck",
         "GFree_stepdown", "MainMotor", "SideMotorR", "SideMotorL", "CapR", "CapL", "MainGear", "WSGearPrint", "GCoins",
         "Battery", "GSwitchA", "GSwitchB", "GStriker", "GArmR", "GArmL", "GSideExtR", "GSideExtL", "GSwitchHolderA", "GSwitchHolderB"]
expected = {("GBoard_steck", "GFree_steck"), ("GArmR", "GSideExtR"), ("GArmL", "GSideExtL"), ("GStriker", "GSwitchA"), ("GStriker", "GSwitchB")}
def ov(a, b):
    try: return a.common(b).Volume if a.BoundBox.intersect(b.BoundBox) else 0.0
    except Exception: return -1
def cz(s):
    sols = s.Solids or [s]
    return sum(x.Volume * x.CenterOfMass.z for x in sols) / sum(x.Volume for x in sols)
P.ws_tilt = 18.0
for s in (-20, 0, 20):
    P.shift = s; rec()
    sh = {n: g(n).Shape for n in ["PendulumFrame"] + loose}
    bad = [n for n, x in sh.items() if x.isNull() or not x.isValid()]
    names = list(sh); r = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = ov(sh[a], sh[b])
            if abs(v) > 0.01 and (a, b) not in expected: r[(a, b)] = round(v, 2)
    w(f"shift {s}: invalid {bad}; frame solids {len(sh['PendulumFrame'].Solids)}, carriage solids {len(sh['BatteryCase'].Solids)}; "
      f"gear-rack {sh['WSGearPrint'].distToShape(bg.rack(bg.P(P)))[0]:.3f}; motor-frame {sh['WSMotor'].distToShape(sh['PendulumFrame'])[0]:.2f}; "
      f"carriage-frame {sh['BatteryCase'].distToShape(sh['PendulumFrame'])[0]:.2f}; motor COM z {cz(sh['WSMotor']):.2f}; unexpected overlaps {r}")
P.shift = 0; rec()
d.save(); w("saved")
for n, fn, up in (("PendulumFrame", "pendulum_frame", V(1, 0, 0)), ("BatteryCase", "carriage", V(1, 0, 0))):
    m = MeshPart.meshFromShape(Shape=g(n).Shape, LinearDeflection=0.01, AngularDeflection=0.1, Relative=False)
    m.transform(App.Placement(V(), App.Rotation(up, V(0, 0, 1))).toMatrix())
    b = m.BoundBox; m.translate(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, -b.ZMin)
    m.write(ROOT + "print_v3/" + fn + ".stl")
    ovh = sum(fc.Area for fc in m.Facets if fc.Normal.z < -0.72 and min(q[2] for q in fc.Points) > 0.3)
    w(f"{fn}: solid {m.isSolid()} nonmanifold {m.hasNonManifolds()} parts {m.countComponents()} overhang {ovh:.0f} mm2")
o.close()
