import sys, math
sys.path.append("/app/freecad/Mod/PartDesign"); sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, InvoluteGearFeature, ballgen3 as bg
V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_ringgear_v3.FCStd"); P = d.getObject("Params"); g = d.getObject
o = open(ROOT + "_out.txt", "w")
def w(s): o.write(str(s) + "\n"); o.flush()
grp = P.getGroupOfProperty("battery_length")
new = [("xt60_width", "App::PropertyLength", "XT60 male housing width (long side, along x)", 15.5),
       ("xt60_thickness", "App::PropertyLength", "XT60 male housing thickness (radial)", 8.1),
       ("xt60_length", "App::PropertyLength", "XT60 male housing length (rear face to mating face)", 16.0),
       ("xt60_hold", "App::PropertyLength", "Housing length held in the cradle (the rest sticks out for the female)", 9.0),
       ("xt60_fit", "App::PropertyLength", "Cradle clearance per side", 0.2),
       ("xt60_angle", "App::PropertyAngle", "Cradle position around the axle (0 = on the +y flank at axle height, plug axis up; negative = lower, tangent to the holder)", -20.0)]
if "xt60_front_z" in P.PropertiesList: P.removeProperty("xt60_front_z")
for n, t, doc, v in new:
    if n not in P.PropertiesList:
        P.addProperty(t, n, grp, doc)
    setattr(P, n, v)
if not g("GXT60"): bg.make(d, "GXT60", "XT60", P, "XT60 battery plug (male in the cradle + mated female)")
g("GCableRibs").Label = "Cable raceways, winders and XT60 cradle"
def rec():
    for ob in d.Objects:
        if hasattr(ob, "Kind"): ob.touch()
    for n in ("HalfBoxR", "HalfBoxL"):
        if g(n): g(n).touch()
    d.recompute()
rec()
bad = [ob.Name for ob in d.Objects if hasattr(ob, "Shape") and not ob.TypeId.startswith("App::") and (ob.Shape.isNull() or not ob.Shape.isValid())]
w(f"invalid: {bad}")
fr = g("PendulumFrame").Shape
w(f"frame solids {len(fr.Solids)} vol {fr.Volume:.0f}")
x = g("GXT60").Shape
w("xt60 bbox " + str(x.BoundBox))
w("xt60 max 3D radius %.2f (shell inner 93.5)" % max(v.Point.Length for v in x.Vertexes))
cr = bg.xt60_cradle(bg.P(P))
w("cradle bbox " + str(cr.BoundBox) + f" valid {cr.isValid()} solids {len(cr.Solids)}")
def ov(a, b):
    try: return "%.3f" % a.common(b).Volume
    except Exception as e: return f"err {e}"
w(f"xt60 x frame {ov(x, fr)}  x CapR {ov(x, g('CapR').Shape)}  x SideMotorR {ov(x, g('SideMotorR').Shape)}")
w(f"xt60 x ShellRightJ {ov(x, g('ShellRightJ').Shape)}  frame x CapR {ov(fr, g('CapR').Shape)}")
w(f"frame dist CapR {fr.distToShape(g('CapR').Shape)[0]:.2f}, cradle dist CapR {cr.distToShape(g('CapR').Shape)[0]:.2f}, xt60 dist CapR {x.distToShape(g('CapR').Shape)[0]:.2f}, xt60 dist shell {x.distToShape(g('ShellRightJ').Shape)[0]:.2f}, cradle dist shell {cr.distToShape(g('ShellRightJ').Shape)[0]:.2f}")
w(f"xt60 dist frame {x.distToShape(fr)[0]:.2f}")
for s in (-20, 0, 20):
    P.shift = s
    rec()
    bc = g("BatteryCase").Shape
    w(f"shift {s}: cradle dist carriage {cr.distToShape(bc)[0]:.2f}, xt60 dist carriage {x.distToShape(bc)[0]:.2f}, cradle dist WSMotor {cr.distToShape(g('WSMotor').Shape)[0]:.2f}, frame x carriage {ov(fr, bc)}")
P.shift = 0
rec()
d.save()
w("saved")
o.close()
