"""Mass properties of the current coin-free Ø220 assembly for the steering model.

Reads saved shapes only. Does not recompute or save the document.
Masses are estimates: legacy BOM for motors, battery and boards, sliced-shell
densities scaled onto the current shell volumes, and the printed-density rules
from CAD/tools/verify_simple_balance.py. Not a bench weighing.
"""
import json
import sys

import FreeCAD as App

SRC = sys.argv[1]
OUT = sys.argv[2]

SHELL = {"InstalledPiece291", "InstalledPiece292"}
# Parts that rotate about Y with Motion.WS. The planet's extra spin is ignored:
# its centre stays on the swing, which is what the steering offset needs.
SWING = {
    "InstalledPiece325", "InstalledPiece326", "InstalledPiece327", "IndexedMotorShaft004",
    "SwingBalanceMass",
}
# Installed main drive. The group is empty; these solids are the saved drive.
MAIN = {
    "MainStator", "MainRotor", "MainPinion", "MainRearKeeper", "MainRearKeeperScrew",
    "MainRearKeeperScrew001", "MainHubBush", "MainThrustRing", "MainThrustRing001",
    "MainFrontCirclip", "MainDrawer",
}
SKIP_NAME_PARTS = ("Bench", "Service", "Locator", "Proof")
MOTOR_MASS = {
    "ws": (0.280, {"InstalledPiece325"}),
    "sideL": (0.280, {"SideLStator", "SideLRotor"}),
    "sideR": (0.280, {"SideRStator", "SideRRotor"}),
    "main": (0.280, {"MainStator", "MainRotor"}),
    "pitchL": (0.220, {f"PitchLPart{s}" for s in ["", "001", "002", "003", "004", "005"]}),
    "pitchR": (0.220, {f"PitchRPart{s}" for s in ["", "001", "002", "003", "004", "005"]}),
    "handL": (0.220, {f"HandLPart{s}" for s in ["", "001", "002", "003", "004", "005"]}),
    "handR": (0.220, {f"HandRPart{s}" for s in ["", "001", "002", "003", "004", "005"]}),
}
BOM_G = {
    "BatteryStock": 80.0,
    "SteckStock": 13.0,
    "StepdownStock": 15.0,
}
# Old V2 sliced PETG mass / saved solid volume, g/mm^3. Applied to the current shells.
SHELL_RHO = {
    "InstalledPiece291": 165.66 / 176153.7,
    "InstalledPiece292": 202.12 / 229737.6,
}
FRAME = {"ConnectedTrialFrame", "AxialRightBayFrame", "ServiceFrame", "AxialBayBridge"}
CAP = {"InstalledPiece219", "InstalledPiece226"}


def label_of(obj):
    return obj.Label or ""


def skip(name, label):
    if any(p in name for p in SKIP_NAME_PARTS):
        return True
    low = label.lower()
    return any(k in low for k in ("service fixture", "proof stock", "headroom", "clearance"))


def rho_g_per_mm3(name, label):
    if name in SHELL_RHO:
        return SHELL_RHO[name]
    if name in FRAME:
        return 0.553 / 1000
    if name in CAP or label in ("CapL", "CapR"):
        return 0.734 / 1000
    if name == "InstalledPiece327":
        return 0.92 / 1000
    low = f"{name} {label}".lower()
    if "bronze" in low:
        return 8.4 / 1000
    if "brass" in low:
        return 8.5 / 1000
    if any(k in low for k in ("screw", "nut", "washer", "circlip", "bearing", "steel", "insert", "shaft")):
        return 7.85 / 1000
    if "pinion" not in low and ("_pin" in low or " pin" in low):
        return 7.85 / 1000
    if "belt" in low:
        return 1.15 / 1000
    if "pinion" in low or "gear" in low:
        return 0.90 / 1000
    return 0.85 / 1000


def group_ids(doc, name):
    out = []
    obj = doc.getObject(name)
    if obj is None:
        return out
    kids = list(getattr(obj, "Group", []) or [])
    if not kids:
        out.append(name)
    for kid in kids:
        out.extend(group_ids(doc, kid.Name))
    return out


def solid_props(solid):
    vol = float(solid.Volume)
    com = solid.CenterOfMass
    # About the solid centre of mass, mm^5.
    inertia = solid.MatrixOfInertia
    I = [[float(inertia.A11), float(inertia.A12), float(inertia.A13)],
         [float(inertia.A12), float(inertia.A22), float(inertia.A23)],
         [float(inertia.A13), float(inertia.A23), float(inertia.A33)]]
    c = [float(com.x), float(com.y), float(com.z)]
    return vol, c, I


doc = App.openDocument(SRC)
physical = []
asm = doc.getObject("PhysicalAssembly")
for child in asm.Group:
    if child.Name == "PoleProposal":
        continue
    physical.extend(group_ids(doc, child.Name))
wanted = []
seen = set()
for name in physical + sorted(MAIN):
    if name in seen:
        continue
    seen.add(name)
    obj = doc.getObject(name)
    if obj is None or not hasattr(obj, "Shape"):
        continue
    if skip(name, label_of(obj)):
        continue
    shape = obj.Shape
    if shape.isNull() or shape.Volume < 0.01:
        continue
    placed = shape.copy()
    placed.Placement = obj.getGlobalPlacement()
    wanted.append((name, label_of(obj), placed))

motor_of = {}
for gid, (_mass, names) in MOTOR_MASS.items():
    for name in names:
        motor_of[name] = gid

raw = []
for name, label, shape in wanted:
    solids = list(shape.Solids)
    if not solids:
        continue
    vol = 0.0
    for solid in solids:
        v, _c, _I = solid_props(solid)
        if v > 0.01:
            vol += v
    if vol <= 0.01:
        continue
    if name in BOM_G:
        mass_g = BOM_G[name]
        rule = "legacy BOM"
    elif name in motor_of:
        mass_g = None
        rule = "motor group " + motor_of[name]
    else:
        mass_g = rho_g_per_mm3(name, label) * vol
        rule = "density"
    body = "shell" if name in SHELL else "swing" if name in SWING else "pend"
    raw.append({"name": name, "label": label, "body": body, "vol": vol, "mass_g": mass_g,
                "rule": rule, "shape": shape, "motor": motor_of.get(name)})

for gid, (mass_kg, _names) in MOTOR_MASS.items():
    parts = [p for p in raw if p["motor"] == gid]
    vol = sum(p["vol"] for p in parts)
    if vol <= 0:
        print("MISSING motor group", gid)
        continue
    for p in parts:
        p["mass_g"] = mass_kg * 1000 * p["vol"] / vol
        p["rule"] = f"motor {gid} {mass_kg:.3f} kg over CAD volume"

# XT60 pair shares the legacy 15 g connector allowance.
xt = [p for p in raw if p["name"] in ("V78XT60Female", "V78XT60Male")]
xt_vol = sum(p["vol"] for p in xt)
if xt_vol > 0:
    for p in xt:
        p["mass_g"] = 15.0 * p["vol"] / xt_vol
        p["rule"] = "legacy XT60 15 g"

parts_out = []
buckets = {"shell": [], "pend": [], "swing": []}
for p in raw:
    shape = p.pop("shape")
    mass_g = p["mass_g"]
    k = mass_g * 1e-3 / p["vol"]  # kg/mm^3
    acc_m = 0.0
    acc_c = [0.0, 0.0, 0.0]
    acc_I = [[0.0, 0.0, 0.0] for _ in range(3)]
    for solid in shape.Solids:
        vol, c, Ig = solid_props(solid)
        if vol <= 0.01:
            continue
        m = k * vol
        acc_m += m
        for i in range(3):
            acc_c[i] += m * c[i]
        # geometric inertia about this solid COM, scaled to kg*mm^2, then shift to part COM later
        for a in range(3):
            for b in range(3):
                acc_I[a][b] += Ig[a][b] * k
    if acc_m <= 0:
        continue
    c = [v / acc_m for v in acc_c]
    # Ig was about each solid COM; parallel-axis the pieces onto the part COM.
    I = [[0.0, 0.0, 0.0] for _ in range(3)]
    # Re-walk to apply parallel axis properly. acc_I summed COM inertias without shift.
    I = acc_I
    # Correct parallel axis: rebuild.
    I = [[0.0, 0.0, 0.0] for _ in range(3)]
    for solid in shape.Solids:
        vol, cs, Ig = solid_props(solid)
        if vol <= 0.01:
            continue
        m = k * vol
        r = [cs[i] - c[i] for i in range(3)]
        rr = r[0] * r[0] + r[1] * r[1] + r[2] * r[2]
        for a in range(3):
            for b in range(3):
                I[a][b] += Ig[a][b] * k + m * ((rr if a == b else 0.0) - r[a] * r[b])
    c_m = [v * 1e-3 for v in c]
    I_si = [[v * 1e-6 for v in row] for row in I]  # kg*mm^2 -> kg*m^2
    rec = {"name": p["name"], "label": p["label"], "body": p["body"], "g": round(mass_g, 2),
           "rule": p["rule"], "com_mm": [round(v, 3) for v in c]}
    parts_out.append(rec)
    buckets[p["body"]].append({"m": acc_m, "c": c_m, "I": I_si})


def combine(items):
    m = sum(p["m"] for p in items)
    c = [sum(p["m"] * p["c"][i] for p in items) / m for i in range(3)]
    I = [[0.0, 0.0, 0.0] for _ in range(3)]
    for p in items:
        r = [p["c"][i] - c[i] for i in range(3)]
        rr = sum(v * v for v in r)
        for a in range(3):
            for b in range(3):
                I[a][b] += p["I"][a][b] + p["m"] * ((rr if a == b else 0.0) - r[a] * r[b])
    return {"m": m, "c": c, "I": I}


bodies = {k: combine(v) for k, v in buckets.items() if v}
shell_r = 0.0
for name in SHELL:
    obj = doc.getObject(name)
    sh = obj.Shape.copy()
    sh.Placement = obj.getGlobalPlacement()
    for face in sh.Faces:
        surf = face.Surface
        if getattr(surf, "Radius", None) and type(surf).__name__ == "Sphere":
            shell_r = max(shell_r, float(surf.Radius))

swing = buckets["swing"]
sm = sum(p["m"] for p in swing)
sc = [sum(p["m"] * p["c"][i] for p in swing) / sm for i in range(3)]
# Rotation about Y through the CAD origin. Metres.
def ry(c, deg):
    from math import cos, sin, radians
    a = radians(deg)
    x, y, z = c
    return [x * cos(a) + z * sin(a), y, -x * sin(a) + z * cos(a)]

report = {
    "source": SRC,
    "shell_radius_m": shell_r / 1000,
    "bodies": bodies,
    "swing_com_m": {"0": sc, "90": ry(sc, 90), "-90": ry(sc, -90)},
    "part_count": {k: len(v) for k, v in buckets.items()},
    "mass_g": {k: round(sum(p["m"] for p in v) * 1000, 1) for k, v in buckets.items()},
    "parts": parts_out,
    "assumptions": [
        "No coins in this file. Swing is Motion.WS, rotation about +Y, ±90°, gear 3.4.",
        "Main gear ratio is Motion.MainInput = 3 * ShellRoll.",
        "Motor masses are estimates: 0.280 kg on WS, both side stators and the main stator; 0.220 kg on each 17HS3401S (Pitch L/R, Hand L/R).",
        "Shell mass uses the old sliced PETG density of each half on the current volume.",
        "Battery 80 g, Steck 13 g, step-down 15 g, XT60 pair 15 g. Printed densities follow verify_simple_balance.py.",
        "Bench, service-fixture and proof solids are left out. PoleProposal is left out.",
    ],
}
with open(OUT, "w") as f:
    json.dump(report, f)
print("shell radius mm", round(shell_r, 3))
for k, b in bodies.items():
    cmm = [round(v * 1000, 2) for v in b["c"]]
    print(f"{k:6} {report['mass_g'][k]:8.1f} g  n={report['part_count'][k]:3}  com mm {cmm}")
print("swing COM mm at 0/90/-90", [[round(v * 1000, 2) for v in report["swing_com_m"][a]] for a in ("0", "90", "-90")])
print("wrote", OUT)
