import json
import math
import sys

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part
import InvoluteGearFeature
import ballgen6 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
cfg = json.load(open(ROOT + sys.argv[-1] if sys.argv[-1].endswith(".json") else ROOT + "_chk6.json"))
d = App.openDocument(ROOT + cfg["file"])
P = d.getObject("Params")
p = bg.P(P)
out = open(ROOT + cfg.get("out", "_out.txt"), "w")
V = App.Vector

FIXED = ["PendulumFrame", "GArmPlateR", "GSwitchA", "GSwitchB", "MainMotor", "MainGear", "SideMotorR", "SideMotorL",
         "CapR", "CapL", "GSideExtR", "GSideExtL", "GBoard_cnc", "GBoard_steck", "GBoard_stepdown", "GFree_cnc",
         "GFree_steck", "GFree_stepdown", "GBallast", "GStriker", "Battery", "GXT60", "ShellRightJ", "ShellLeftJ",
         "PoleBearingR", "PoleBearingL", "GArmGearR", "GArmGearL", "GArmPinionR", "GArmPinionL"]
fixed = {n: d.getObject(n).Shape for n in FIXED if d.getObject(n)}
P.swing = 0
pin0 = d.getObject("WSGearPrint").Shape.copy()
mot0 = bg.motor_model0(p)


def moving(sw):
    P.swing = sw
    arm0 = bg.case_outer(p).cut(bg.case_cavity(p)).fuse(bg.case_snap(p))
    return dict(arm=bg.ry(arm0, sw), motor=bg.ry(mot0, sw), pinion=bg.ry(pin0, sw))


def vol(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


EXPECT = {("pinion", "GArmPlateR")}
if cfg.get("sweep", True):
    for sw in cfg["angles"]:
        M = moving(sw)
        hits = []
        for mn, ms in M.items():
            for fn, fs in fixed.items():
                if (mn, fn) in EXPECT:
                    continue
                v = vol(ms, fs)
                if abs(v) > 0.01:
                    b = ms.common(fs).BoundBox if v > 0 else None
                    where = f"[{b.XMin:.0f}..{b.XMax:.0f},{b.YMin:.0f}..{b.YMax:.0f},{b.ZMin:.0f}..{b.ZMax:.0f}]" if b else ""
                    hits.append(f"{mn}x{fn}={v:.2f}{where}")
        for a, b in (("arm", "motor"), ("arm", "pinion")):
            v = vol(M[a], M[b])
            if abs(v) > 0.01:
                hits.append(f"{a}x{b}={v:.2f}")
        out.write(f"swing {sw:6.1f}: {' '.join(hits) if hits else 'clear'}\n")
        out.flush()
    P.swing = 0

if cfg.get("static", True):
    names = list(fixed)
    skip = {("ShellRightJ", "ShellLeftJ"), ("GBoard_cnc", "GFree_cnc"), ("GBoard_steck", "GFree_steck"),
            ("GBoard_stepdown", "GFree_stepdown")}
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
    parts = [
        ("frame", sh("PendulumFrame"), ("rho", 0.553), "fix"),
        ("caps", sh("CapR").fuse(sh("CapL")), ("rho", 0.734), "fix"),
        ("side ext + arms", sh("GSideExtR").fuse([sh("GSideExtL"), sh("GArmR"), sh("GArmL")]), ("rho", 0.85), "fix"),
        ("main pinion", sh("MainGear"), ("rho", 0.77), "fix"),
        ("fixed WS gear + screw", sh("GArmPlateR"), ("rho", 0.85), "fix"),
        ("back plug", sh("GStriker"), ("rho", 0.9), "fix"),
        ("main motor", sh("MainMotor"), ("g", 280), "fix"),
        ("side motor R", sh("SideMotorR"), ("g", 280), "fix"),
        ("side motor L", sh("SideMotorL"), ("g", 280), "fix"),
        ("arm gear R", sh("GArmGearR"), ("rho", 0.85), "fix") if d.getObject("GArmGearR") else None,
        ("arm gear L", sh("GArmGearL"), ("rho", 0.85), "fix") if d.getObject("GArmGearL") else None,
        ("arm pinion R", sh("GArmPinionR"), ("rho", 0.9), "fix") if d.getObject("GArmPinionR") else None,
        ("arm pinion L", sh("GArmPinionL"), ("rho", 0.9), "fix") if d.getObject("GArmPinionL") else None,
        ("CNC board", sh("GBoard_cnc"), ("g", 40), "fix"),
        ("ESP + MPU", sh("GBoard_steck"), ("g", 13), "fix"),
        ("stepdown", sh("GBoard_stepdown"), ("g", 15), "fix"),
        ("switches", sh("GSwitchA").fuse(sh("GSwitchB")), ("g", 2), "fix"),
        ("pole bearings (inner)", sh("PoleBearingR").fuse(sh("PoleBearingL")), ("g", 12), "fix"),
        ("wires, leads", sh("PendulumFrame"), ("g", 35), "fix"),
        ("battery", sh("Battery"), ("g", 80), "fix"),
        ("XT60 pair + leads", sh("GXT60"), ("g", 15), "fix"),
        ("back ballast", sh("GBallast"), ("g", 13.2 * int(p.ballast_coins)), "fix"),
        ("WS motor", mot0, ("g", 280), "arm"),
        ("WS motor lead", mot0, ("g", 5), "arm"),
        ("cradle print", sh("BatteryCase"), ("rho", 0.92), "arm"),
        ("pinion", sh("WSGearPrint"), ("rho", 0.9), "arm"),
    ]
    parts = [q for q in parts if q]
    if int(p.arm_pack) > 0:
        parts.append(("cradle coins", sh("GCoins"), ("g", 3.0 * sum(bg._coin_count(p, y0, y1) for _, _, y0, y1 in bg.arm_coin_tubes(p))), "arm"))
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
    Xa = tot["arm"][1].x / 1000
    Yf, Ya = tot["fix"][1].y / 1000, tot["arm"][1].y / 1000
    Y = Yf + Ya
    Mp = Mf + Ma; Mt = Mp + shell / 1000
    out.write(f"fixed {Mf:.3f} kg S_r {Sf:.2f} Y_r {Yf:.2f} | arm {Ma:.3f} kg S_m {Sa:.2f} X_m {Xa:.2f} Y_m {Ya:.2f} kg mm "
              f"(arm COM depth {Sa / Ma:.1f} mm)\n")
    D = math.hypot(Y, Sf + Sa) / Mt
    out.write(f"pendulum {Mp:.3f} kg | shell {shell:.0f} g | ball {Mt:.3f} kg | rest COM depth {D:.2f} mm, pitch hang "
              f"{math.degrees(math.atan2(Y, Sf + Sa)):.1f} deg\n")
    for th in cfg.get("lean_angles", (30, 60, 80, 90, -30, -60, -90)):
        t = math.radians(th)
        xs = Sa * math.sin(t) + Xa * math.cos(t)
        zs = Sf + Sa * math.cos(t) - Xa * math.sin(t)
        x0 = Xa
        lean = math.degrees(math.atan2(xs, math.hypot(Y, zs)))
        out.write(f"  swing {th}: lean {lean:.1f} deg\n")
    out.write(f"  (at swing 0 the cradle's x offset leans it {math.degrees(math.atan2(Xa, math.hypot(Y, Sf + Sa))):.1f} deg)\n")

if cfg.get("overhang", True):
    def overhang(s, up, tol=0.2):
        """Area (mm2) of downward faces when printed with `up` as the build direction, excluding the bed face, binned
        by 10 mm cells."""
        up = V(*up)
        vs, tris = s.tessellate(0.05)
        hmin = min(v.dot(up) for v in vs)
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
            if n.dot(up) < -0.707 and cx.dot(up) > hmin + tol:
                total += ar
                k = (round(cx.x / 10) * 10, round(cx.y / 10) * 10, round(cx.z / 10) * 10)
                cells[k] = cells.get(k, 0) + ar
        return total, cells

    if cfg.get("overhang_ref"):
        r = App.openDocument(ROOT + cfg["overhang_ref"])
        t4, c4 = overhang(r.getObject("PendulumFrame").Shape, (1, 0, 0))
        t5, c5 = overhang(d.getObject("PendulumFrame").Shape, (1, 0, 0))
        out.write(f"frame overhang {cfg['overhang_ref']} {t4:.0f} mm2, this {t5:.0f} mm2; cells that grew:\n")
        for k in sorted(set(c4) | set(c5), key=lambda k: -(c5.get(k, 0) - c4.get(k, 0))):
            dv = c5.get(k, 0) - c4.get(k, 0)
            if dv > 15:
                out.write(f"    cell {k}: +{dv:.0f}\n")
    up_arm = (0, 1, 0) if bg.bevel(p) else (0, -1, 0)
    for name, s, up in (("cradle", d.getObject("BatteryCase").Shape, up_arm), ("fixed gear", d.getObject("GArmPlateR").Shape, (0, 1, 0))):
        tot_, cells = overhang(s, up)
        out.write(f"overhang {name} (build {up}): {tot_:.0f} mm2\n")
        for k, v in sorted(cells.items(), key=lambda kv: -kv[1])[:12]:
            if v > 3:
                out.write(f"    cell {k}: {v:.0f}\n")
out.close()
