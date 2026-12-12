"""Collision checks for the end-stop holders after the wire bay change (v5 arm sweep, v3.1 carriage travel)."""
import sys, math
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, InvoluteGearFeature
import ballgen5 as b5, ballgen31 as b31
V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
o = open(ROOT + "_sw_chk_out.txt", "w")


def w(s):
    o.write(s + "\n"); o.flush()


def ov(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


def turned(sw, axis, ang):
    """Switch turned 90 deg about its plunger axis (wrong way round)."""
    s = sw.copy(); c = sw.BoundBox.Center
    s.rotate(c, axis, ang)
    return s


# ---------------- v5
d = App.openDocument(ROOT + "Ball_v5.FCStd"); P = d.getObject("Params"); p = b5.P(P); g = d.getObject
H = {n: g(n).Shape for n in ("GSwitchHolderA", "GSwitchHolderB")}
S = {n: g(n).Shape for n in ("GSwitchA", "GSwitchB")}
w(f"v5 switch in holder: A {ov(S['GSwitchA'], H['GSwitchHolderA']):.3f} B {ov(S['GSwitchB'], H['GSwitchHolderB']):.3f} mm3")
for k in ("A", "B"):
    sw, hd = S["GSwitch" + k], H["GSwitchHolder" + k]
    c = b5.endstop_geom(p)
    t = sw.copy(); t.rotate(V(sw.BoundBox.Center.x, c["ys"], c["zs"]), V(1, 0, 0), 90)
    w(f"v5 switch {k} turned 90 deg overlaps holder {ov(t, hd):.2f} mm3 (should be > 0: only fits legs to +-y)")
fixed = ["PendulumFrame", "WSMotor", "GBoard_cnc", "GBoard_steck", "GBoard_stepdown", "GFree_cnc", "GFree_steck",
         "GFree_stepdown", "MainMotor", "MainGear", "SideMotorR", "SideMotorL", "CapR", "CapL", "GCableRibs", "GXT60",
         "Battery", "GBallast", "GStriker", "ShellRightJ", "ShellLeftJ"]
for hn, hs in list(H.items()) + list(S.items()):
    hits = []
    for n in fixed:
        if g(n):
            v = ov(hs, g(n).Shape)
            if abs(v) > 0.01:
                hits.append(f"{n}={v:.2f}")
    w(f"v5 static {hn}: {' '.join(hits) or 'clear'}")
for sw in (0, 30, 60, 75, 85, 88, 89, 90, -30, -60, -75, -85, -88, -89, -90):
    P.swing = sw
    T = Part.makeSphere(p.arm_trim_radius)
    arm = b5.case_outer(p).cut(b5.case_cavity(p)).common(T)
    mov = dict(arm=arm, plateR=b5.arm_plate(p, 1), plateL=b5.arm_plate(p, -1), heads=b5.ry(b5.arm_screw_heads0(p), sw),
               coins=b5.coins_model(p), coupler=b5.ry(g("WSGearPrint").Shape.copy(), sw))
    hits, dmin = [], 99
    for mn, ms in mov.items():
        for hn, hs in list(H.items()) + list(S.items()):
            v = ov(ms, hs)
            if abs(v) > 0.01:
                hits.append(f"{mn}x{hn}={v:.2f}")
            if mn == "arm":
                dmin = min(dmin, ms.distToShape(hs)[0])
    w(f"v5 swing {sw:4d}: {' '.join(hits) or 'clear'} (arm-holder/switch min dist {dmin:.2f})")
P.swing = 0
App.closeDocument(d.Name)

# ---------------- v3.1
d = App.openDocument(ROOT + "Ball_v3_1.FCStd"); P = d.getObject("Params"); p = b31.P(P); g = d.getObject


def rec():
    for ob in d.Objects:
        if hasattr(ob, "Kind"):
            ob.touch()
    d.recompute()


H = {n: g(n).Shape.copy() for n in ("GSwitchHolderA", "GSwitchHolderB")}
S = {n: g(n).Shape.copy() for n in ("GSwitchA", "GSwitchB")}
w(f"v31 switch in holder: A {ov(S['GSwitchA'], H['GSwitchHolderA']):.3f} B {ov(S['GSwitchB'], H['GSwitchHolderB']):.3f} mm3")
rack = g("GRack").Shape.copy(); frame = g("PendulumFrame").Shape.copy()
for k in ("A", "B"):
    sw = S["GSwitch" + k]
    w(f"v31 switch {k} x rack {ov(sw, rack):.3f} x frame {ov(sw, frame):.3f}; holder {k} x rack {ov(H['GSwitchHolder' + k], rack):.3f} x frame {ov(H['GSwitchHolder' + k], frame):.3f}")
    t = sw.copy(); xs, x_pt, xf, rc, tc = b31.endstop_geom(p)
    ax = V(1, 0, 0)
    cen = b31.mframe(Part.Vertex(V(xf, tc, -rc)), p).Point
    cen.x = sw.BoundBox.Center.x
    t.rotate(cen, ax, 90)
    w(f"v31 switch {k} turned 90 deg overlaps holder+rack {ov(t, H['GSwitchHolder' + k]) + ov(t, rack):.2f} mm3 (should be > 0)")
fixed = ["WSMotor", "GXT60", "SideMotorR", "SideMotorL", "CapR", "CapL", "GCableRibs", "MainMotor", "MainGear",
         "GBoard_cnc", "GBoard_steck", "GBoard_stepdown", "GFree_cnc", "GFree_steck", "GFree_stepdown", "GBattery",
         "GBallast", "ShellRightJ", "ShellLeftJ"]
for hn, hs in list(H.items()) + list(S.items()):
    hits = []
    for n in fixed:
        if g(n):
            v = ov(hs, g(n).Shape)
            if abs(v) > 0.01:
                hits.append(f"{n}={v:.2f}")
    w(f"v31 static {hn}: {' '.join(hits) or 'clear'}")
# the shell turns about x: radial clearance of the holders to the shell over their x range
for hn, hs in H.items():
    vs, _ = hs.tessellate(0.05)
    rmax = max(math.hypot(v.y, v.z) for v in vs)
    bb = hs.BoundBox
    for sh in ("ShellRightJ", "ShellLeftJ"):
        tube = Part.makeCylinder(120, bb.XLength + 1, V(bb.XMin - 0.5, 0, 0), V(1, 0, 0)).cut(
            Part.makeCylinder(rmax + 0.5, bb.XLength + 1, V(bb.XMin - 0.5, 0, 0), V(1, 0, 0)))
        shell = g(sh).Shape
        inside = Part.makeCylinder(rmax + 0.5, bb.XLength + 1, V(bb.XMin - 0.5, 0, 0), V(1, 0, 0))
        w(f"v31 {hn} max radius {rmax:.2f}: shell {sh} inside r+0.5 over its x range {ov(inside, shell):.3f} mm3")
smax = P.shift_max.Value
for s in (-smax, -smax + 2, 0, smax - 2, smax):
    P.shift = s; rec()
    mv = {n: g(n).Shape for n in ("BatteryCase", "WSMotor", "WSGearPrint", "GCoins", "GBattery", "GXT60")}
    hits, dm = [], 99
    for mn, ms in mv.items():
        for hn, hs in list(H.items()) + list(S.items()):
            v = ov(ms, hs)
            if abs(v) > 0.01:
                hits.append(f"{mn}x{hn}={v:.2f}")
        v = ov(ms, rack)
        if abs(v) > 0.01 and mn != "WSGearPrint":
            hits.append(f"{mn}xrack={v:.2f}")
    dm = min(mv["BatteryCase"].distToShape(H[h])[0] for h in H)
    w(f"v31 shift {s:6.1f}: {' '.join(hits) or 'clear'} carriage-holder dist {dm:.2f}")
P.shift = 0; rec()
App.closeDocument(d.Name)
o.close()
