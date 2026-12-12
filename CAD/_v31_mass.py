"""Mass model: per-part mass and centre of mass, the pendulum's first moment S (kg mm below the axle), the
moving mass and the lean it gives at full weight shift. Same mass sources as sim/build_params.py."""
import sys, math, json
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App, Part, InvoluteGearFeature
V = App.Vector
ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
cfg = json.load(open(ROOT + "_mass.json"))
d = App.openDocument(ROOT + cfg["doc"])
P = d.getObject("Params")
g = d.getObject
o = open(ROOT + "_v31_out.txt", "a")
def w(s): o.write(str(s) + "\n"); o.flush()


def com(s):
    sols = s.Solids or [s]
    v = sum(x.Volume for x in sols)
    c = V()
    for x in sols:
        c += x.CenterOfMass * (x.Volume / v)
    return c, v


# printed parts: grams per cm3 of CAD volume, from the v2 re-slice (frame 192 g, carriage 48 g, caps 10.6 g)
RHO = dict(frame=0.553, carriage=0.92, cap=0.734, small=0.85, gear=0.77, holder=0.9)
coin_n = int(getattr(P, "coin_layers", 0)) * 2
v31 = "carriage_coins" in P.PropertiesList
parts = [
    ("frame", "PendulumFrame", ("rho", "frame"), "fix"),
    ("cap R", "CapR", ("rho", "cap"), "fix"), ("cap L", "CapL", ("rho", "cap"), "fix"),
    ("ext R", "GSideExtR", ("rho", "small"), "fix"), ("ext L", "GSideExtL", ("rho", "small"), "fix"),
    ("arm R", "GArmR", ("rho", "small"), "fix"), ("arm L", "GArmL", ("rho", "small"), "fix"),
    ("main pinion", "MainGear", ("rho", "gear"), "fix"),
    ("main motor", "MainMotor", ("g", 280), "fix"),
    ("side motor R", "SideMotorR", ("g", 280), "fix"), ("side motor L", "SideMotorL", ("g", 280), "fix"),
    ("CNC", "GBoard_cnc", ("g", 40), "fix"), ("ESP+MPU", "GBoard_steck", ("g", 13), "fix"),
    ("stepdown", "GBoard_stepdown", ("g", 15), "fix"),
    ("switches", "GSwitchA", ("g", 2), cfg.get("switch_body", "fix")),
    ("switch holders", "GSwitchHolderA", ("g", 2.1), cfg.get("switch_body", "fix")),
    ("bearings inner", "PoleBearingR", ("g", 12), "fix"),
    ("wires", "PendulumFrame", ("g", 40), "fix"),
    ("XT60", "GXT60", ("g", 15), "fix"),
    ("WS motor", "WSMotor", ("g", 280), "mov"),
    ("WS gear", "WSGearPrint", ("g", 1.1), "mov"),
    ("striker", "GStriker", ("g", 0.3), "mov"),
    ("carriage", "BatteryCase", ("rho", "carriage"), "mov"),
]
if v31:
    parts += [("battery", "GBattery", ("g", 80), "fix"), ("ballast coins", "GBallast", ("g", 13.2 * coin_n), "fix"),
              ("carriage coins", "GCoins", ("g", 13.2 * int(P.carriage_coins)), "mov")]
    parts = [q for q in parts if q[1] != "GStriker"]
else:
    parts += [("battery", "Battery", ("g", 80), cfg.get("battery_body", "mov")),
              ("coins", "GCoins", ("g", 13.2 * coin_n), cfg.get("coin_body", "mov"))]
for extra in cfg.get("extra", []):
    parts.append(tuple(extra[:2]) + ((extra[2], extra[3]), extra[4]))
tot = {"fix": [0.0, V()], "mov": [0.0, V()]}
w(f"===== {cfg['doc']} {cfg.get('tag', '')}")
for name, obj, (kind, val), body in parts:
    ob = g(obj)
    if ob is None:
        w(f"  (missing {obj})"); continue
    c, vol = com(ob.Shape)
    m = RHO[val] * vol / 1000.0 if kind == "rho" else val
    tot[body][0] += m; tot[body][1] += c * m
    w(f"  {name:16s} {body} {m:7.1f} g at ({c.x:6.1f}, {c.y:6.1f}, {c.z:6.1f})")
shell = 165.66 + 202.12 + 2 * 1.21 + 12
Mf, Mm = tot["fix"][0] / 1000, tot["mov"][0] / 1000
Sf, Sm = -tot["fix"][1].z / 1000, -tot["mov"][1].z / 1000
Y = (tot["fix"][1].y + tot["mov"][1].y) / 1000
Mp = Mf + Mm; Mt = Mp + shell / 1000
S = math.hypot(Sf + Sm, Y)
travel = cfg["travel"]
lean = math.degrees(math.atan2(Mm * travel, S))
w(f"fixed {Mf:.3f} kg, moving {Mm:.3f} kg (COM z {-Sm / Mm:.1f}), travel +-{travel} mm -> m*dx {Mm * travel:.2f} kg mm")
w(f"S {S:.2f} kg mm (z part {Sf + Sm:.2f}, y part {Y:.2f}: frame hangs {math.degrees(math.atan2(Y, Sf + Sm)):.1f} deg pitched)")
w(f"pendulum {Mp:.3f} kg COM depth {S / Mp:.1f} mm | ball {Mt:.3f} kg COM depth {S / Mt:.2f} mm | lean at full shift {lean:.1f} deg")
o.close()
