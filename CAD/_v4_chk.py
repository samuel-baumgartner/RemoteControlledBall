import json
import math
import sys

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import Part
import InvoluteGearFeature
import ballgen4 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
cfg = json.load(open(ROOT + "_chk.json"))
d = App.openDocument(ROOT + "Ball_v4.FCStd")
P = d.getObject("Params")
p = bg.P(P)
out = open(ROOT + "_out.txt", "w")
V = App.Vector

FIXED = ["PendulumFrame", "WSMotor", "GSwitchHolderA", "GSwitchHolderB", "GSwitchA", "GSwitchB", "MainMotor", "MainGear",
         "SideMotorR", "SideMotorL", "CapR", "CapL", "GSideExtR", "GSideExtL", "GBoard_cnc", "GBoard_steck", "GBoard_stepdown",
         "GFree_cnc", "GFree_steck", "GFree_stepdown", "GBallast", "GStriker", "ShellRightJ", "ShellLeftJ", "PoleBearingR",
         "PoleBearingL"]
fixed = {n: d.getObject(n).Shape for n in FIXED if d.getObject(n)}


def moving(sw):
    P.swing = sw
    T = Part.makeSphere(p.arm_trim_radius)
    arm = bg.case_outer(p).cut(bg.case_cavity(p)).fuse(bg.case_snap(p)).common(T)
    bat = bg.ry(Part.makeBox(p.battery_length, p.battery_height, p.battery_width, V(-p.battery_length / 2, p.battery_y0, p.battery_z0)), sw)
    cpl = bg.ry(d.getObject("WSGearPrint").Shape.copy(), sw)
    return dict(arm=arm, battery=bat, coins=bg.coins_model(p), xt60=bg.xt60_model(p), coupler=cpl)


def vol(a, b):
    if not a.BoundBox.intersect(b.BoundBox):
        return 0.0
    try:
        return a.common(b).Volume
    except Exception:
        return -1.0


# coupler model in the doc is at swing 0 (saved state)
P.swing = 0
res = {}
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
        for a, b in (("arm", "battery"), ("arm", "coins"), ("arm", "xt60"), ("arm", "coupler"), ("battery", "coins")):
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

if cfg.get("mass", True):
    # (object or builder, mass g or density g/cm3 tag, body)
    def sh(n):
        return d.getObject(n).Shape

    P.swing = 0
    A = bg.arm_geom(p)
    arm_shape = d.getObject("BatteryCase").Shape
    parts = [
        ("frame", sh("PendulumFrame"), ("rho", 0.553), "fix"),
        ("caps", sh("CapR").fuse(sh("CapL")), ("rho", 0.734), "fix"),
        ("side ext + arms", sh("GSideExtR").fuse([sh("GSideExtL"), sh("GArmR"), sh("GArmL")]), ("rho", 0.85), "fix"),
        ("main pinion", sh("MainGear"), ("rho", 0.77), "fix"),
        ("endstop holders", sh("GSwitchHolderA").fuse(sh("GSwitchHolderB")), ("rho", 0.9), "fix"),
        ("ballast spacer", sh("GStriker"), ("rho", 0.9), "fix"),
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
        ("ballast coins", sh("GBallast"), ("g", 13.2 * int(p.ballast_coins)), "fix"),
        ("arm print", arm_shape, ("rho", 0.92), "arm"),
        ("coupler", sh("WSGearPrint"), ("rho", 0.8), "arm"),
        ("battery", sh("Battery"), ("g", 80), "arm"),
        ("arm coins", sh("GCoins"), ("g", 13.2 * 2 * int(p.coin_layers)), "arm"),
        ("XT60 pair + leads", sh("GXT60"), ("g", 15), "arm"),
    ]
    tot = {"fix": [0, V()], "arm": [0, V()]}
    for name, s, (kind, val), body in parts:
        m = val * s.Volume / 1000.0 if kind == "rho" else val
        c = s.CenterOfMass if hasattr(s, "CenterOfMass") else s.Solids[0].CenterOfMass
        if not hasattr(s, "CenterOfMass") or s.ShapeType == "Compound":
            vs = sum(x.Volume for x in s.Solids)
            c = V()
            for x in s.Solids:
                c += x.CenterOfMass * (x.Volume / vs)
        tot[body][0] += m
        tot[body][1] += c * m
        out.write(f"  {name:24s} {body:4s} {m:7.1f} g  at ({c.x:6.1f}, {c.y:6.1f}, {c.z:6.1f})\n")
    shell = sum(sh(n).Volume for n in ("ShellRightJ", "ShellLeftJ")) * 0.88 / 1000 + 12
    Mf, Ma = tot["fix"][0] / 1000, tot["arm"][0] / 1000
    Sf, Sa = -tot["fix"][1].z / 1000, -tot["arm"][1].z / 1000
    Yp = (tot["fix"][1].y + tot["arm"][1].y) / 1000
    Mp = Mf + Ma; Mt = Mp + shell / 1000
    out.write(f"fixed {Mf:.3f} kg S_r {Sf:.2f} kg mm | arm {Ma:.3f} kg S_m {Sa:.2f} kg mm (arm COM depth {Sa / Ma:.1f} mm)\n")
    out.write(f"pendulum {Mp:.3f} kg COM depth {(Sf + Sa) / Mp:.1f} mm | shell {shell:.0f} g | ball {Mt:.3f} kg COM depth {(Sf + Sa) / Mt:.2f} mm\n")
    out.write(f"pitch: sum m*y {Yp:.2f} kg mm -> frame hangs {math.degrees(math.atan2(Yp, Sf + Sa)):.1f} deg\n")
    for th in (30, 60, 90):
        t = math.radians(th)
        out.write(f"  swing {th}: lean {math.degrees(math.atan2(Sa * math.sin(t), Sf + Sa * math.cos(t))):.1f} deg\n")
    out.write(f"S_r without ballast {Sf - 13.2e-3 * int(p.ballast_coins) * -bg.mag_geom(p)['z0']:.2f}; one ballast coin adds ~{13.2e-3 * (-bg.mag_geom(p)['z0'] - 1.2):.2f} kg mm\n")
out.close()
