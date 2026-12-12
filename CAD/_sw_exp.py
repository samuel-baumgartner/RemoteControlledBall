"""Re-export the parts changed by the end-stop wire bay update (v5 holders, v3.1 holders + frame)."""
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, Mesh, MeshPart, InvoluteGearFeature
V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
o = open(ROOT + "_sw_exp_out.txt", "w")


def mesh(shape, fine=True):
    return MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01 if fine else 0.05,
                                  AngularDeflection=0.1 if fine else 0.2, Relative=False)


def export(shape, path, up, write=True):
    m = mesh(shape)
    m.transform(App.Placement(V(), App.Rotation(up, V(0, 0, 1))).toMatrix())
    b = m.BoundBox; m.translate(-(b.XMin + b.XMax) / 2, -(b.YMin + b.YMax) / 2, -b.ZMin)
    if write:
        m.write(path)
    b = m.BoundBox
    ov = sum(fc.Area for fc in m.Facets if fc.Normal.z < -0.72 and min(q[2] for q in fc.Points) > 0.3)
    o.write(f"{path.split('/')[-1]} up {tuple(up)}: {'written' if write else 'test'}, solid {m.isSolid()} nonmanifold "
            f"{m.hasNonManifolds()} parts {m.countComponents()}, overhang {ov:.0f} mm2, size {b.XLength:.1f} x "
            f"{b.YLength:.1f} x {b.ZLength:.1f}\n")
    o.flush()
    return ov


d = App.openDocument(ROOT + "Ball_v5.FCStd"); g = d.getObject
for k in ("A", "B"):
    sh = g("GSwitchHolder" + k).Shape
    oz = export(sh, ROOT + f"print_v5/switch_holder_{k}.stl", V(0, 0, 1), write=False)
    oy = export(sh, ROOT + f"print_v5/switch_holder_{k}.stl", V(0, 1, 0), write=False)
    export(sh, ROOT + f"print_v5/switch_holder_{k}.stl", V(0, 1, 0) if oy < oz else V(0, 0, 1))
    mesh(sh).write(ROOT + f"_ren5/switch_holder_{k}.stl")
    mesh(g("GSwitch" + k).Shape, False).write(ROOT + f"_ren5/GSwitch{k}.stl")
App.closeDocument(d.Name)

d = App.openDocument(ROOT + "Ball_v3_1.FCStd"); g = d.getObject
export(g("PendulumFrame").Shape, ROOT + "print_v3_1/pendulum_frame.stl", V(1, 0, 0))
export(g("GSwitchHolderA").Shape, ROOT + "print_v3_1/switch_holder_A.stl", V(-1, 0, 0))
export(g("GSwitchHolderB").Shape, ROOT + "print_v3_1/switch_holder_B.stl", V(1, 0, 0))
for n in ("PendulumFrame", "GRack", "GSwitchA", "GSwitchB", "GSwitchHolderA", "GSwitchHolderB"):
    mesh(g(n).Shape).write(ROOT + "_obs31/asm/" + n + ".stl")
App.closeDocument(d.Name)
o.close()
