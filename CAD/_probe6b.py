import sys, math
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, InvoluteGearFeature
V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v5.FCStd")
out = open(ROOT + "_out.txt", "w")
def box(x0, x1, y0, y1, z0, z1): return Part.makeBox(x1-x0, y1-y0, z1-z0, V(x0, y0, z0))
def sh(n): return d.getObject(n).Shape
fixed = {n: sh(n) for n in ["SideMotorR", "SideMotorL", "CapR", "CapL", "MainMotor", "MainGear", "MainHolderBox",
         "GElectronicsTrays", "GCableRibs", "GBoard_cnc", "GBoard_steck", "GBoard_stepdown", "GFree_cnc", "GFree_steck",
         "GFree_stepdown", "GWebMain"]}
for s in (1, -1):
    fixed["holderwall%+d" % s] = sh("HolderCylR" if s > 0 else "HolderCylL").common(box(-80, 80, -24.35, 24.35, -40, 40))
ring = sh("RingSweep")
ball = Part.makeSphere(200).cut(Part.makeSphere(93.5 - 0.6))
fixed["ring"] = ring; fixed["ball"] = ball
fixed["bay"] = box(-16.6, 16.6, 6.4, 27.9, -43, 36)
def chamfer_box(x0, x1, y0, y1, z0, z1, axis):
    b = box(x0, x1, y0, y1, z0, z1)
    d_ = {"y": V(0,1,0), "z": V(0,0,1)}[axis]
    e = [e for e in b.Edges if abs(abs((e.Vertexes[1].Point - e.Vertexes[0].Point).normalize().dot(d_)) - 1) < 1e-6]
    return b.makeChamfer(4.5, e)
def ry(s, a):
    s = s.copy(); s.rotate(V(0,0,0), V(0,1,0), -a); return s
def env_A(dep=30.0, y0=28.5):
    yf = y0 + 39.5
    m = chamfer_box(-21.15, 21.15, y0, yf, -dep-21.15, -dep+21.15, "y")
    conn = box(-8.1, 8.1, y0, y0 + 9.4, -dep-21.15-8, -dep-21.15+0.1)
    t = 2.5
    cradle = box(-21.45-t, 21.45+t, y0, yf, -dep+21.15+0.3-0.01, -4)
    sides = box(-21.45-t, 21.45+t, y0, yf, -dep, -dep+21.5).cut(box(-21.45, 21.45, y0-1, yf+1, -dep-1, -dep+21.45))
    plate = chamfer_box(-21.15, 21.15, yf, yf+3, -dep-21.15, -dep+21.15, "y").fuse(box(-9, 9, yf, yf+3, -dep, 9))
    hub = Part.makeCylinder(9, yf + 3 - y0, V(0, y0, 0), V(0,1,0))
    pin = Part.makeCylinder(8.5, 6, V(0, yf + 3.5, -dep), V(0,1,0))
    return dict(motor=m.fuse(conn), arm=cradle.fuse([sides, plate, hub]), pinion=pin)
def env_A2(yc=49.65, zf=-18.5, cs=-1):
    m = chamfer_box(-21.15, 21.15, yc-21.15, yc+21.15, zf-39.5, zf, "z")
    conn = box(21.0, 29.15, yc-8.1, yc+8.1, zf-39.5, zf-39.5+9.4)
    if cs < 0: conn = box(-29.15, -21.0, yc-8.1, yc+8.1, zf-39.5, zf-39.5+9.4)
    plate = box(-21.45-2.5, 21.45+2.5, yc-21.45-2.5, yc+21.45+2.5, zf, zf+3)
    hub = Part.makeCylinder(9, yc - 6 - 28.5, V(0, 28.5, 0), V(0,1,0))
    web = box(-6, 6, 28.5, yc - 10, zf, -4)
    pin = Part.makeCone(3, 7.5, 7, V(0, yc, zf + 3.5), V(0,0,1))
    return dict(motor=m.fuse(conn), arm=plate.fuse([hub, web]), pinion=pin)
def run(name, env, angles):
    out.write(f"== {name}\n")
    for a in angles:
        hits = []
        for mn, ms in env.items():
            s = ry(ms, a)
            for fn, fs in fixed.items():
                if not s.BoundBox.intersect(fs.BoundBox): continue
                v = s.common(fs).Volume
                if v > 0.05:
                    b = s.common(fs).BoundBox
                    hits.append(f"{mn}x{fn}={v:.1f}[{b.XMin:.0f}..{b.XMax:.0f},{b.YMin:.0f}..{b.YMax:.0f},{b.ZMin:.0f}..{b.ZMax:.0f}]")
        out.write(f"  {a:6.1f}: {' '.join(hits) or 'clear'}\n"); out.flush()
bay = box(-17, 17, 2.4, 23.9, -43, 36)
for n, f in fixed.items():
    if bay.BoundBox.intersect(f.BoundBox):
        c = bay.common(f)
        if c.Volume > 0.05:
            for so in c.Solids:
                b = so.BoundBox; out.write(f"bay x {n}: {so.Volume:.1f} [{b.XMin:.1f}..{b.XMax:.1f},{b.YMin:.1f}..{b.YMax:.1f},{b.ZMin:.1f}..{b.ZMax:.1f}]\n")
for nm, blk in (("swA", box(8, 27, 22.3, 36, 23.95, 34)), ("swA2a", box(33, 45, 22, 36, -14, 2)), ("swA2b", box(-45, -14, 22, 36, 21.15, 33)), ("xt60", box(-1, 17.5, -7, 2.4, -47, -27))):
    for n, f in fixed.items():
        if blk.BoundBox.intersect(f.BoundBox):
            c = blk.common(f)
            if c.Volume > 0.05:
                b = c.BoundBox; out.write(f"{nm} x {n}: {c.Volume:.1f} [{b.XMin:.1f}..{b.XMax:.1f},{b.YMin:.1f}..{b.YMax:.1f},{b.ZMin:.1f}..{b.ZMax:.1f}]\n")
tr = fixed["GElectronicsTrays"]
for so in tr.Solids:
    b = so.BoundBox; out.write(f"tray solid {so.Volume:.0f} [{b.XMin:.1f}..{b.XMax:.1f},{b.YMin:.1f}..{b.YMax:.1f},{b.ZMin:.1f}..{b.ZMax:.1f}]\n")
out.close()
