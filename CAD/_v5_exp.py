import os
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part
import Mesh
import MeshPart
import InvoluteGearFeature
import ballgen5 as bg

V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
OUT, REN = ROOT + "print_v5/", ROOT + "_ren5/"
os.makedirs(OUT, exist_ok=True); os.makedirs(REN, exist_ok=True)
d = App.openDocument(ROOT + "Ball_v5.FCStd"); P = d.getObject("Params"); g = d.getObject; p = bg.P(P)
o = open(ROOT + "_out.txt", "w")


def w(s):
    o.write(s + "\n"); o.flush()


parts = [("PendulumFrame", "pendulum_frame", V(1, 0, 0)), ("BatteryCase", "swing_arm", V(1, 0, 0)),
         ("GArmPlateR", "arm_end_plate_right", V(1, 0, 0)), ("GArmPlateL", "arm_end_plate_left", V(-1, 0, 0)),
         ("WSGearPrint", "arm_coupler_15T", V(0, -1, 0)), ("MainGear", "main_pinion_gear_20T", V(-1, 0, 0)),
         ("GSideExtR", "shaft_extension_right", V(1, 0, 0)), ("GSideExtL", "shaft_extension_left", V(-1, 0, 0)),
         ("GArmR", "arm_right", V(-1, 0, 0)), ("GArmL", "arm_left", V(1, 0, 0)),
         ("CapR", "cap_right", V(1, 0, 0)), ("CapL", "cap_left", V(-1, 0, 0)),
         ("ShellRightJ", "shell_right", V(1, 0, 0)), ("ShellLeftJ", "shell_left", V(-1, 0, 0)),
         ("GSwitchHolderA", "switch_holder_A", V(0, 0, 1)), ("GSwitchHolderB", "switch_holder_B", V(0, 0, 1)),
         ("GStriker", "back_tube_plug", V(-1, 0, 0))]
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
for n in ("SideMotorR", "SideMotorL", "MainMotor", "WSMotor", "Battery", "GCoins", "GXT60", "GBallast", "GBoard_cnc",
          "GBoard_steck", "GBoard_stepdown", "GSwitchA", "GSwitchB", "PoleBearingR", "PoleBearingL"):
    MeshPart.meshFromShape(Shape=g(n).Shape, LinearDeflection=0.05, AngularDeflection=0.2, Relative=False).write(REN + n + ".stl")
P.swing = 90
T = Part.makeSphere(p.arm_trim_radius)
arm90 = bg.case_outer(p).cut(bg.case_cavity(p)).common(T).fuse([bg.arm_plate(p, 1), bg.arm_plate(p, -1)])
MeshPart.meshFromShape(Shape=arm90, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False).write(REN + "arm_90.stl")
MeshPart.meshFromShape(Shape=bg.coins_model(p), LinearDeflection=0.05, AngularDeflection=0.2, Relative=False).write(REN + "coins_90.stl")
P.swing = 0
w("done")
o.close()
