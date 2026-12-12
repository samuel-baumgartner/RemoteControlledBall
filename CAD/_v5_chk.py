import json
import math
import sys

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part
import InvoluteGearFeature
import ballgen5 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
cfg = json.load(open(ROOT + "_chk.json"))
d = App.openDocument(ROOT + cfg.get("file", "Ball_v5.FCStd"))
P = d.getObject("Params")
p = bg.P(P)
out = open(ROOT + "_out.txt", "w")
V = App.Vector

FIXED = ["PendulumFrame", "WSMotor", "GSwitchHolderA", "GSwitchHolderB", "GSwitchA", "GSwitchB", "MainMotor", "MainGear",
         "SideMotorR", "SideMotorL", "CapR", "CapL", "GSideExtR", "GSideExtL", "GBoard_cnc", "GBoard_steck", "GBoard_stepdown",
         "GFree_cnc", "GFree_steck", "GFree_stepdown", "GBallast", "GStriker", "Battery", "GXT60", "ShellRightJ", "ShellLeftJ",
         "PoleBearingR", "PoleBearingL"]
fixed = {n: d.getObject(n).Shape for n in FIXED if d.getObject(n)}


def moving(sw):
    P.swing = sw
    T = Part.makeSphere(p.arm_trim_radius)
    arm = bg.case_outer(p).cut(bg.case_cavity(p)).common(T)
    cpl = bg.ry(d.getObject("WSGearPrint").Shape.copy(), sw)
    return dict(arm=arm, plateR=bg.arm_plate(p, 1), plateL=bg.arm_plate(p, -1), heads=bg.ry(bg.arm_screw_heads0(p), sw),
                coins=bg.coins_model(p), coupler=cpl)


def vol(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


P.swing = 0
if cfg.get("sweep", True):
    for sw in cfg["angles"]:
        M = moving(sw)
        hits = []
        for mn, ms in M.items():
            for fn, fs in fixed.items():
                if mn == "coupler" and fn == "WSMotor":
                    continue
                v = vol(ms, fs)
                if abs(v) > 0.01:
                    hits.append(f"{mn}x{fn}={v:.2f}")
        for a, b in (("arm", "coins"), ("arm", "coupler"), ("plateR", "coins"), ("plateL", "coins"), ("arm", "plateR"), ("arm", "plateL")):
            v = vol(M[a], M[b])
            if abs(v) > 0.01:
                hits.append(f"{a}x{b}={v:.2f}")
        out.write(f"swing {sw:6.1f}: {' '.join(hits) if hits else 'clear'}\n")
        out.flush()
    P.swing = 0

if cfg.get("static", True):
    names = list(fixed)
    skip = {("ShellRightJ", "ShellLeftJ"), ("GBoard_cnc", "GFree_cnc"), ("GBoard_steck", "GFree_steck"),
            ("GBoard_stepdown", "GFree_stepdown"), ("GSwitchHolderA", "GSwitchA"), ("GSwitchHolderB", "GSwitchB")}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if (a, b) in skip or (b, a) in skip:
                continue
            v = vol(fixed[a], fixed[b])
            if abs(v) > 0.01:
                out.write(f"static {a} x {b} = {v:.2f}\n")
    out.flush()


def com(s):
    if s.ShapeType == "Compound" or not hasattr(s, "CenterOfMass"):
        vs = sum(x.Volume for x in s.Solids)
        c = V()
        for x in s.Solids:
            c += x.CenterOfMass * (x.Volume / vs)
        return c
    return s.CenterOfMass


if cfg.get("mass", True):
    def sh(n):
        return d.getObject(n).Shape

    P.swing = 0
    A = bg.arm_geom(p)
    parts = [
        ("frame", sh("PendulumFrame"), ("rho", 0.553), "fix"),
        ("caps", sh("CapR").fuse(sh("CapL")), ("rho", 0.734), "fix"),
        ("side ext + arms", sh("GSideExtR").fuse([sh("GSideExtL"), sh("GArmR"), sh("GArmL")]), ("rho", 0.85), "fix"),
        ("main pinion", sh("MainGear"), ("rho", 0.77), "fix"),
        ("endstop holders", sh("GSwitchHolderA").fuse(sh("GSwitchHolderB")), ("rho", 0.9), "fix"),
        ("back plug", sh("GStriker"), ("rho", 0.9), "fix"),
        ("main motor", sh("MainMotor"), ("g", 280), "fix"),
        ("side motor R", sh("SideMotorR"), ("g", 280), "fix"),
        ("side motor L", sh("SideMotorL"), ("g", 280), "fix"),
        ("WS motor", sh("WSMotor"), ("g", 280), "fix"),
        ("CNC board", sh("GBoard_cnc"), ("g", 40), "fix"),
        ("ESP + MPU", sh("GBoard_steck"), ("g", 13), "fix"),
        ("stepdown", sh("GBoard_stepdown"), ("g", 15), "fix"),
        ("switches", sh("GSwitchA").fuse(sh("GSwitchB")), ("g", 2), "fix"),
        ("pole bearings (inner)", sh("PoleBearingR").fuse(sh("PoleBearingL")), ("g", 12), "fix"),
        ("wires, leads", sh("PendulumFrame"), ("g", 40), "fix"),
        ("battery", sh("Battery"), ("g", 80), "fix"),
        ("XT60 pair + leads", sh("GXT60"), ("g", 15), "fix"),
        ("back coins", sh("GBallast"), ("g", 13.2 * int(p.ballast_coins)), "fix"),
        ("arm print", sh("BatteryCase"), ("rho", 0.92), "arm"),
        ("arm plates", sh("GArmPlateR").fuse(sh("GArmPlateL")), ("rho", 0.92), "arm"),
        ("plate screws", bg.arm_screw_heads0(p), ("g", 4 * 0.8), "arm"),
        ("coupler", sh("WSGearPrint"), ("rho", 0.8), "arm"),
        ("arm coins", sh("GCoins"), ("g", 3.0 * (A["n0"] + A["n1"])), "arm"),
    ]
    tot = {"fix": [0, V()], "arm": [0, V()]}
    for name, s, (kind, val), body in parts:
        m = val * s.Volume / 1000.0 if kind == "rho" else val
        c = com(s)
        tot[body][0] += m
        tot[body][1] += c * m
        out.write(f"  {name:24s} {body:4s} {m:7.1f} g  at ({c.x:6.1f}, {c.y:6.1f}, {c.z:6.1f})\n")
    shell = sum(sh(n).Volume for n in ("ShellRightJ", "ShellLeftJ")) * 0.88 / 1000 + 12
    Mf, Ma = tot["fix"][0] / 1000, tot["arm"][0] / 1000
    Sf, Sa = -tot["fix"][1].z / 1000, -tot["arm"][1].z / 1000
    Yf, Ya = tot["fix"][1].y / 1000, tot["arm"][1].y / 1000
    Y = Yf + Ya
    Mp = Mf + Ma; Mt = Mp + shell / 1000
    out.write(f"coins: tube0 {A['n0']} tube1 {A['n1']} (10 Rp) | back {int(p.ballast_coins)} (5 CHF)\n")
    out.write(f"fixed {Mf:.3f} kg S_r {Sf:.2f} Y_r {Yf:.2f} | arm {Ma:.3f} kg S_m {Sa:.2f} Y_m {Ya:.2f} kg mm (arm COM depth {Sa / Ma:.1f} mm)\n")
    D = math.hypot(Y, Sf + Sa) / Mt
    out.write(f"pendulum {Mp:.3f} kg | shell {shell:.0f} g | ball {Mt:.3f} kg | rest COM depth {D:.2f} mm, pitch hang "
              f"{math.degrees(math.atan2(Y, Sf + Sa)):.1f} deg\n")
    for th in (30, 60, 80, 90):
        t = math.radians(th)
        lean = math.degrees(math.atan2(Sa * math.sin(t), math.hypot(Y, Sf + Sa * math.cos(t))))
        out.write(f"  swing {th}: lean {lean:.1f} deg\n")
    b = bg.back_geom(p)
    out.write(f"one back coin adds ~{13.2e-3 * -(b['z'] - p.coin_fit):.2f} kg mm to S_r\n")

if cfg.get("overhang", True):
    def overhang(s, sign=1, tol=0.2):
        """Area (mm2) of downward faces when printed with +sign*x up, excluding the bed face, binned by 10 mm cells."""
        vs, tris = s.tessellate(0.05)
        xmin = min(sign * v.x for v in vs)
        cells = {}
        total = 0
        for t in tris:
            a, b_, c = vs[t[0]], vs[t[1]], vs[t[2]]
            n = (b_ - a).cross(c - a)
            ar = n.Length / 2
            if ar < 1e-9:
                continue
            n.normalize()
            cx = (a + b_ + c) * (1 / 3)
            if sign * n.x < -0.707 and sign * cx.x > xmin + tol:
                total += ar
                k = (round(cx.x / 10) * 10, round(cx.y / 10) * 10, round(cx.z / 10) * 10)
                cells[k] = cells.get(k, 0) + ar
        return total, cells

    if cfg.get("overhang_ref"):
        r = App.openDocument(ROOT + cfg["overhang_ref"])
        t4, c4 = overhang(r.getObject("PendulumFrame").Shape)
        t5, c5 = overhang(d.getObject("PendulumFrame").Shape)
        out.write(f"frame overhang {cfg['overhang_ref']} {t4:.0f} mm2, v5 {t5:.0f} mm2; cells that grew:\n")
        for k in sorted(set(c4) | set(c5), key=lambda k: -(c5.get(k, 0) - c4.get(k, 0))):
            dv = c5.get(k, 0) - c4.get(k, 0)
            if dv > 15:
                out.write(f"    cell {k}: +{dv:.0f}\n")
    for name, s, sign in (("frame", d.getObject("PendulumFrame").Shape, 1), ("arm", d.getObject("BatteryCase").Shape, 1),
                          ("plateR", d.getObject("GArmPlateR").Shape, 1), ("plateL", d.getObject("GArmPlateL").Shape, -1)):
        tot_, cells = overhang(s, sign)
        out.write(f"overhang {name}: {tot_:.0f} mm2\n")
        for k, v in sorted(cells.items(), key=lambda kv: -kv[1])[:25]:
            if v > 3:
                out.write(f"    cell {k}: {v:.0f}\n")
out.close()
