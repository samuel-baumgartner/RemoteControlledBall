"""Cross-sections through end-stop switch A with its neighbours (v5 and v3.1). Set VERS / TAG before exec."""
import sys, math
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, InvoluteGearFeature
import importlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
VERS = globals().get("VERS", ["v5", "v31"])
TAG = globals().get("TAG", "before")
FILES = {"v5": ("Ball_v5.FCStd", "ballgen5"), "v31": ("Ball_v3_1.FCStd", "ballgen31")}
log = open(ROOT + "_sw_sec_out.txt", "a")


def faces_of_section(sh, n, d):
    try:
        ws = sh.slice(n, d)
    except Exception:
        return []
    if not ws:
        return []
    try:
        f = Part.makeFace(ws, "Part::FaceMakerBullseye")
    except Exception:
        return []
    tris = []
    for fc in f.Faces:
        vs, ts = fc.tessellate(0.05)
        tris += [[vs[i] for i in t] for t in ts]
    return tris


def plot(ax, shapes, n, d, ij, lim):
    for name, sh, col in shapes:
        tris = faces_of_section(sh, n, d)
        if not tris:
            continue
        polys = [[(v[ij[0]], v[ij[1]]) for v in t] for t in tris]
        ax.add_collection(PolyCollection(polys, facecolors=col, edgecolors=col, linewidths=0.2, alpha=0.75))
    ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1]); ax.set_aspect("equal"); ax.grid(True, lw=0.3)


for ver in VERS:
    fn, mod = FILES[ver]
    bg = importlib.import_module(mod)
    d = App.openDocument(ROOT + fn); P = d.getObject("Params"); p = bg.P(P); g = d.getObject
    if TAG != "before":
        for o in d.Objects:
            if hasattr(o, "Kind"):
                o.touch()
        d.recompute()
    sw = g("GSwitchA").Shape; hd = g("GSwitchHolderA").Shape
    c = sw.BoundBox.Center
    shapes = [("frame", g("PendulumFrame").Shape, "0.6")]
    if ver == "v5":
        for n in ("WSMotor", "GBoard_cnc", "GBoard_stepdown", "GFree_cnc", "WSGearPrint"):
            shapes.append((n, g(n).Shape, "tab:olive"))
        for a in (p.swing_max, p.swing_max - 15):
            P.swing = a
            arm = bg.case_outer(p).cut(bg.case_cavity(p))
            shapes.append(("arm", arm, "tab:red" if a == p.swing_max else "pink"))
        P.swing = 0
    else:
        for n in ("GRack", "WSMotor", "GXT60", "SideMotorR", "CapR", "GCableRibs", "ShellRightJ"):
            if g(n):
                shapes.append((n, g(n).Shape, "tab:olive"))
        sm = P.shift_max.Value
        P.shift = sm
        for o in d.Objects:
            if hasattr(o, "Kind"):
                o.touch()
        d.recompute()
        shapes.append(("carriage", g("BatteryCase").Shape.copy(), "tab:red"))
        shapes.append(("wsmotor_at_max", g("WSMotor").Shape.copy(), "pink"))
        P.shift = 0
        for o in d.Objects:
            if hasattr(o, "Kind"):
                o.touch()
        d.recompute()
    shapes += [("holder", hd, "tab:blue"), ("switch", sw, "k")]
    log.write(f"{ver} {TAG}: switch bb {sw.BoundBox}\n  holder bb {hd.BoundBox} vol {hd.Volume:.0f} solids {len(hd.Solids)} valid {hd.isValid()}\n")
    for nm, s, _ in shapes[:-2]:
        try:
            dist = s.distToShape(hd)[0]
            dsw = s.distToShape(sw)[0]
            log.write(f"  {nm}: dist to holder {dist:.2f}, to switch {dsw:.2f}\n")
        except Exception as e:
            log.write(f"  {nm}: dist failed {e}\n")
    log.flush()
    R = 18
    xb = c.x - 4.5 if ver == "v5" else c.x + 4.5
    fig, axs = plt.subplots(1, 4, figsize=(24, 6.5))
    cfgs = [(V(1, 0, 0), c.x, (1, 2), "x = %.1f (y right, z up)" % c.x, ((c.y - R, c.y + R), (c.z - R, c.z + R))),
            (V(1, 0, 0), xb, (1, 2), "bay x = %.1f (y right, z up)" % xb, ((c.y - R, c.y + R), (c.z - R, c.z + R))),
            (V(0, 1, 0), c.y, (0, 2), "y = %.1f (x right, z up)" % c.y, ((c.x - R, c.x + R), (c.z - R, c.z + R))),
            (V(0, 0, 1), c.z, (0, 1), "z = %.1f (x right, y up)" % c.z, ((c.x - R, c.x + R), (c.y - R, c.y + R)))]
    for ax, (n, dd, ij, title, lim) in zip(axs, cfgs):
        plot(ax, shapes, n, dd, ij, lim)
        ax.set_title(f"{ver} {TAG}: section {title}")
    fig.tight_layout()
    fig.savefig(ROOT + f"_sw_{ver}_{TAG}.png", dpi=110)
    plt.close(fig)
    App.closeDocument(d.Name)
log.close()
