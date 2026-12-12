"""Web clearance, with each boolean isolated so one failure doesn't stop the rest."""
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v7.FCStd")
out = open(ROOT + "_out_v9fit3.txt", "w")
V = App.Vector
names = ("PendulumFrame", "ShellRightJ", "RingGear", "MainMotor", "CapR", "PoleBearingR", "GSideExtR", "GArmR")
objs = {}
for n in names:
    o = d.getObject(n)
    sh = o.Shape if o is not None else None
    objs[n] = sh
    out.write(f"obj {n} null {sh is None or sh.isNull()} solids {0 if sh is None or sh.isNull() else len(sh.Solids)}\n")


def annulus(x0, x1, r0, r1):
    outer = Part.makeCylinder(r1, x1 - x0, V(x0, 0, 0), V(1, 0, 0))
    inner = Part.makeCylinder(max(r0, 0.1), (x1 - x0) + 2, V(x0 - 1, 0, 0), V(1, 0, 0))
    s = outer.cut(inner)
    out.write(f"  annulus vol {s.Volume:.0f} valid {s.isValid()}\n")
    return s


def report(label, s):
    out.write(label + "\n")
    for name, o in objs.items():
        if o is None or o.isNull():
            continue
        try:
            c = s.common(o).Volume
        except Exception as e:
            out.write(f"  {name} ERR {e}\n")
            continue
        if c > 0.5:
            out.write(f"  {name} {c:.0f}\n")
    out.flush()


report("teeth r40-49 x68.5-72.5", annulus(68.5, 72.5, 40, 49))
report("web r8-49 x74.8-78.4", annulus(74.8, 78.4, 8, 49))
report("web r33-49 x74.8-78.4", annulus(74.8, 78.4, 33, 49))
report("web r8-49 x79.0-83.0", annulus(79.0, 83.0, 8, 49))
out.close()
print("fit3 done")
