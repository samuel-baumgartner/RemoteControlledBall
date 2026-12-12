import sys, os, math
sys.path.append("/app/freecad/Mod/PartDesign"); sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, Mesh, MeshPart, InvoluteGearFeature, ballgen31 as bg
V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
OUT = ROOT + "print_v3_1/"
ASM = ROOT + "_obs31/asm/"
os.makedirs(OUT, exist_ok=True); os.makedirs(ASM, exist_ok=True)
d = App.openDocument(ROOT + "Ball_v3_1.FCStd"); g = d.getObject; P = d.getObject("Params")
o = open(ROOT + "_v31_out.txt", "w")
def rec():
    for ob in d.Objects:
        if hasattr(ob, "Kind"): ob.touch()
    d.recompute()


def mesh(shape):
    return MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.1, Relative=False)


def export(shape, fn, down):
    """down: the part's direction that faces the bed."""
    m = mesh(shape)
    m.transform(App.Placement(V(), App.Rotation(down, V(0, 0, -1))).toMatrix())
    b = m.BoundBox; m.translate(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, -b.ZMin)
    m.write(OUT + fn + ".stl")
    ov = sum(fc.Area for fc in m.Facets if fc.Normal.z < -0.72 and min(q[2] for q in fc.Points) > 0.3)
    o.write(f"{fn}: solid {m.isSolid()} nonmanifold {m.hasNonManifolds()} parts {m.countComponents()} overhang {ov:.0f} mm2 "
            f"size {b.XLength:.1f} x {b.YLength:.1f} x {b.ZLength:.1f}\n")


# sphere margins of the riding parts at full travel
for s in (-P.shift_max.Value, P.shift_max.Value):
    P.shift = s; rec()
    for n in ("WSMotor", "GCoins", "BatteryCase"):
        rm = max(math.sqrt(q.x ** 2 + q.y ** 2 + q.z ** 2) for q in mesh(g(n).Shape).Points)
        o.write(f"shift {s}: {n} max radius {rm:.2f} (ball space {P.inner_ball_radius.Value - P.rotation_gap.Value:.1f}, shell {P.inner_ball_radius.Value:.1f})\n")
P.shift = 0; rec()

mx = lambda: None
export(g("PendulumFrame").Shape, "pendulum_frame", V(-1, 0, 0))
export(g("BatteryCase").Shape, "carriage", V(-1, 0, 0))
export(g("GSwitchHolderA").Shape, "switch_holder_A", V(1, 0, 0))
export(g("GSwitchHolderB").Shape, "switch_holder_B", V(-1, 0, 0))

# assembly meshes (world frame) for previews
for n in ("PendulumFrame", "BatteryCase", "WSMotor", "WSGearPrint", "GCoins", "GBallast", "GBattery", "MainMotor", "MainGear",
          "SideMotorR", "SideMotorL", "CapR", "CapL", "GBoard_cnc", "GBoard_steck", "GBoard_stepdown", "GXT60", "GSwitchA",
          "GSwitchB", "GSwitchHolderA", "GSwitchHolderB", "GRack"):
    mesh(g(n).Shape).write(ASM + n + ".stl")
for s in (P.shift_max.Value, -P.shift_max.Value):
    P.shift = s; rec()
    for n in ("BatteryCase", "WSMotor", "WSGearPrint", "GCoins"):
        mesh(g(n).Shape).write(ASM + n + f"_{int(s):+d}.stl")
P.shift = 0; rec()
o.close()
