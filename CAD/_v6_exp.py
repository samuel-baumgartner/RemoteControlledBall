import json
import os
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part
import Mesh
import MeshPart
import InvoluteGearFeature
import ballgen6 as bg

V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
cfg = json.load(open(ROOT + sys.argv[-1]))
OUT, REN = ROOT + cfg["print"] + "/", ROOT + cfg["ren"] + "/"
os.makedirs(OUT, exist_ok=True); os.makedirs(REN, exist_ok=True)
d = App.openDocument(ROOT + cfg["file"]); P = d.getObject("Params"); g = d.getObject; p = bg.P(P)
o = open(ROOT + cfg["out"], "w")
A2 = bg.bevel(p)


def w(s):
    o.write(s + "\n"); o.flush()


P.swing = 0
parts = [("PendulumFrame", "pendulum_frame", V(1, 0, 0)),
         ("BatteryCase", "ws_motor_cradle", V(0, 1, 0) if A2 else V(0, -1, 0)),
         ("GArmPlateR", "ws_fixed_bevel_gear_%dT" % int(p.ws_bevel_gear_teeth) if A2 else "ws_sun_gear_%dT" % int(p.ws_sun_teeth), V(0, 1, 0)),
         ("WSGearPrint", "ws_bevel_pinion_%dT" % int(p.ws_bevel_pinion_teeth) if A2 else "ws_pinion_%dT" % int(p.ws_gear_teeth),
          V(0, 0, 1) if A2 else V(0, 1, 0)),
         ("MainGear", "main_pinion_gear_20T", V(-1, 0, 0)),
         ("GSideExtR", "shaft_extension_right", V(1, 0, 0)), ("GSideExtL", "shaft_extension_left", V(-1, 0, 0)),
         ("GArmR", "arm_right", V(-1, 0, 0)), ("GArmL", "arm_left", V(1, 0, 0)),
         ("CapR", "cap_right", V(1, 0, 0)), ("CapL", "cap_left", V(-1, 0, 0)),
         ("ShellRightJ", "shell_right", V(1, 0, 0)), ("ShellLeftJ", "shell_left", V(-1, 0, 0)),
         ("GStriker", "back_tube_plug", V(-1, 0, 0))]
if g("GArmLidR"):
    parts += [("GArmLidR", "side_motor_lid_right", V(0, 0, -1)), ("GArmLidL", "side_motor_lid_left", V(0, 0, -1))]
for n, fn, up in parts:
    sh = g(n).Shape
    m = MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.01, AngularDeflection=0.1, Relative=False)
    m.write(REN + fn + ".stl")
    m.transform(App.Placement(V(), App.Rotation(up, V(0, 0, 1))).toMatrix())
    b = m.BoundBox; m.translate(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, -b.ZMin)
    m.write(OUT + fn + ".stl")
    b = m.BoundBox
    ov = sum(fc.Area for fc in m.Facets if fc.Normal.z < -0.72 and min(q[2] for q in fc.Points) > 0.3)
    w(f"{fn}: {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f} mm, solid {m.isSolid()} nonmanifold {m.hasNonManifolds()} "
      f"parts {m.countComponents()}, overhang {ov:.0f} mm2, vol {sh.Volume / 1000:.1f} cm3")
for n in ("SideMotorR", "SideMotorL", "MainMotor", "WSMotor", "Battery", "GXT60", "GBallast", "GBoard_cnc",
          "GBoard_steck", "GBoard_stepdown", "GSwitchA", "GSwitchB", "PoleBearingR", "PoleBearingL"):
    MeshPart.meshFromShape(Shape=g(n).Shape, LinearDeflection=0.05, AngularDeflection=0.2, Relative=False).write(REN + n + ".stl")
mot0 = bg.motor_model0(p)
pin0 = g("WSGearPrint").Shape
for sw in (p.swing_max, -bg.swing_neg(p)):
    P.swing = sw
    tag = "%+d" % round(sw)
    cr = bg.ry(bg.case_outer(p).cut(bg.case_cavity(p)).fuse(bg.case_snap(p)), sw)
    MeshPart.meshFromShape(Shape=cr, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False).write(REN + f"cradle_{tag}.stl")
    MeshPart.meshFromShape(Shape=bg.ry(mot0, sw).fuse(bg.ry(pin0, sw)), LinearDeflection=0.05, AngularDeflection=0.2,
                           Relative=False).write(REN + f"wsmotor_{tag}.stl")
P.swing = 0
w("done")
o.close()
