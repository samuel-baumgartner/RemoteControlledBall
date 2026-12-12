"""Move the coin-free Ø220 mass layout until static balance is near ±50° and 0.8 m/s².

Reads saved shapes, translates existing parts, and may add one steel mass on the
swing. Does not recompute the document. Masses stay the extract_o220_mass.py estimates.
"""
import hashlib
import json
import math
import os
import sys

import FreeCAD as App
import Part

SHELL = {"InstalledPiece291", "InstalledPiece292"}
SWING = {
    "InstalledPiece325", "InstalledPiece326", "InstalledPiece327", "IndexedMotorShaft004",
    "SwingBalanceMass",
}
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
BOM_G = {"BatteryStock": 80.0, "SteckStock": 13.0, "StepdownStock": 15.0}
SHELL_RHO = {
    "InstalledPiece291": 165.66 / 176153.7,
    "InstalledPiece292": 202.12 / 229737.6,
}
FRAME = {"ConnectedTrialFrame", "AxialRightBayFrame", "ServiceFrame", "AxialBayBridge"}
CAP = {"InstalledPiece219", "InstalledPiece226"}
LOWER_GROUPS = (
    "handL", "handR", "pitchL", "pitchR", "main",
)
LIMIT_R = 103.0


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
    obj = doc.getObject(name)
    if obj is None:
        return []
    kids = list(getattr(obj, "Group", []) or [])
    if not kids:
        return [name]
    out = []
    for kid in kids:
        out.extend(group_ids(doc, kid.Name))
    return out


def world_shape(obj):
    shape = obj.Shape.copy()
    shape.Placement = obj.getGlobalPlacement()
    return shape


def translate_world(obj, dx, dy, dz):
    shift = App.Placement(App.Vector(dx, dy, dz), App.Rotation())
    new_global = shift.multiply(obj.getGlobalPlacement())
    parent = None
    if hasattr(obj, "getParentGeoFeatureGroup"):
        parent = obj.getParentGeoFeatureGroup()
    if parent is None:
        obj.Placement = new_global
    else:
        obj.Placement = parent.getGlobalPlacement().inverse().multiply(new_global)
    if hasattr(obj, "purgeTouched"):
        obj.purgeTouched()


def max_corner_r(obj):
    bb = world_shape(obj).BoundBox
    radius = 0.0
    for x in (bb.XMin, bb.XMax):
        for y in (bb.YMin, bb.YMax):
            for z in (bb.ZMin, bb.ZMax):
                radius = max(radius, math.sqrt(x * x + y * y + z * z))
    return radius


def collect(doc):
    physical = []
    asm = doc.getObject("PhysicalAssembly")
    for child in asm.Group:
        if child.Name == "PoleProposal":
            continue
        physical.extend(group_ids(doc, child.Name))
    motor_of = {}
    for gid, (_mass, names) in MOTOR_MASS.items():
        for name in names:
            motor_of[name] = gid
    raw = []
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
        shape = world_shape(obj)
        if shape.isNull() or shape.Volume < 0.01:
            continue
        vol = sum(solid.Volume for solid in shape.Solids if solid.Volume > 0.01)
        if vol <= 0.01:
            continue
        com = App.Vector()
        for solid in shape.Solids:
            if solid.Volume > 0.01:
                com += solid.CenterOfMass * solid.Volume
        com = com / vol
        raw.append({
            "name": name, "label": label_of(obj), "vol": vol,
            "com": [com.x, com.y, com.z], "motor": motor_of.get(name),
            "body": "shell" if name in SHELL else "swing" if name in SWING else "pend",
        })
    for gid, (mass_kg, _names) in MOTOR_MASS.items():
        parts = [p for p in raw if p["motor"] == gid]
        vol = sum(p["vol"] for p in parts)
        if vol <= 0:
            continue
        for p in parts:
            p["mass_g"] = mass_kg * 1000 * p["vol"] / vol
    xt = [p for p in raw if p["name"] in ("V78XT60Female", "V78XT60Male")]
    xt_vol = sum(p["vol"] for p in xt)
    if xt_vol > 0:
        for p in xt:
            p["mass_g"] = 15.0 * p["vol"] / xt_vol
    for p in raw:
        if "mass_g" in p:
            continue
        if p["name"] in BOM_G:
            p["mass_g"] = BOM_G[p["name"]]
        else:
            p["mass_g"] = rho_g_per_mm3(p["name"], p["label"]) * p["vol"]
    moments = {"shell": [0.0, 0.0, 0.0], "pend": [0.0, 0.0, 0.0], "swing": [0.0, 0.0, 0.0]}
    masses = {"shell": 0.0, "pend": 0.0, "swing": 0.0}
    for p in raw:
        m = p["mass_g"] / 1000.0
        body = p["body"]
        masses[body] += m
        for i in range(3):
            moments[body][i] += m * p["com"][i]
    return raw, moments, masses


def snapshot(doc):
    raw, moments, masses = collect(doc)
    for part in raw:
        obj = doc.getObject(part["name"])
        local = obj.getGlobalPlacement().inverse().multVec(App.Vector(*part["com"]))
        part["local"] = [local.x, local.y, local.z]
    return raw, moments, masses


def refresh(doc, raw):
    moments = {"shell": [0.0, 0.0, 0.0], "pend": [0.0, 0.0, 0.0], "swing": [0.0, 0.0, 0.0]}
    masses = {"shell": 0.0, "pend": 0.0, "swing": 0.0}
    for part in raw:
        obj = doc.getObject(part["name"])
        com = obj.getGlobalPlacement().multVec(App.Vector(*part["local"]))
        part["com"] = [com.x, com.y, com.z]
        mass = part["mass_g"] / 1000.0
        masses[part["body"]] += mass
        for i in range(3):
            moments[part["body"]][i] += mass * part["com"][i]
    return moments, masses


def performance(mass, shell, span_mm, radius=0.11, gear=3.0):
    span = span_mm / 1000.0
    meff = mass + 2.0 * shell / 3.0 + 54e-7 * gear * gear / (radius * radius)
    resist0 = 0.25 * radius
    best = 0.0
    for i in range(0, 1801, 2):
        th = math.radians(i / 10.0)
        acc = (9.81 * span * math.sin(th) - resist0) / (meff * radius + span * math.cos(th))
        if acc > best:
            best = acc
    resistance = 2.25
    aa = resistance ** 2
    disc = aa * (11.1 ** 2)
    current = math.sqrt(disc) / aa
    torque = 0.43 * min(current, 0.7071 * 1.5) / 1.7
    amotor = (0.8 * gear * torque - resist0) / (meff * radius)
    atrac = 0.5 * 9.81 - 0.25 / max(mass, 0.1)
    return max(0.0, min(best, amotor, atrac))


def evaluate(moments, masses):
    fixed = [moments["shell"][i] + moments["pend"][i] for i in range(3)]
    swing = moments["swing"]
    samples = []
    for i in range(1801):
        t = math.radians(-90.0 + i * 0.1)
        mx = fixed[0] + swing[0] * math.cos(t) - swing[2] * math.sin(t)
        mz = fixed[2] + swing[0] * math.sin(t) + swing[2] * math.cos(t)
        my = fixed[1] + swing[1]
        samples.append(math.degrees(math.atan2(mx, math.hypot(my, mz))))
    my0 = fixed[1] + swing[1]
    mz0 = fixed[2] + swing[2]
    span = math.hypot(my0, mz0)
    mass = masses["shell"] + masses["pend"] + masses["swing"]
    return {
        "left_deg": min(samples),
        "right_deg": max(samples),
        "accel_m_s2": performance(mass, masses["shell"], span),
        "S_kg_mm": span,
        "fixed_kg_mm": fixed,
        "swing_kg_mm": swing,
        "mass_kg": mass,
    }


def fits(obj, limit=LIMIT_R):
    return max_corner_r(obj) <= limit


def move_group(doc, names, dx, dy, dz):
    moved = []
    for name in names:
        obj = doc.getObject(name)
        if obj is None or not hasattr(obj, "Shape"):
            continue
        translate_world(obj, dx, dy, dz)
        moved.append(name)
    return moved


def group_moment_z(raw, names):
    total = 0.0
    for p in raw:
        if p["name"] in names:
            total += (p["mass_g"] / 1000.0) * p["com"][2]
    return total


def main():
    src = sys.argv[1]
    out_fcstd = sys.argv[2]
    out_json = sys.argv[3]
    doc = App.openDocument(src)
    log = []
    raw, moments, masses = snapshot(doc)
    base = evaluate(moments, masses)
    before = {}
    for obj in doc.Objects:
        if hasattr(obj, "Placement"):
            base_pos = obj.Placement.Base
            quat = obj.Placement.Rotation.Q
            before[obj.Name] = [base_pos.x, base_pos.y, base_pos.z, quat[0], quat[1], quat[2], quat[3]]
    log.append({"step": "start", **{k: base[k] for k in ("left_deg", "right_deg", "accel_m_s2", "S_kg_mm")}})
    print("START", round(base["left_deg"], 2), round(base["right_deg"], 2), round(base["accel_m_s2"], 3), flush=True)

    # Center the fixed mass on X. Y is already the offset the swing has to beat.
    pend_m = masses["pend"]
    if pend_m > 0:
        dx = -moments["pend"][0] / pend_m
        names = [p["name"] for p in raw if p["body"] == "pend"]
        move_group(doc, names, dx, 0, 0)
        log.append({"step": "center_x", "dx_mm": dx, "count": len(names)})
        print("center x", round(dx, 3), flush=True)

    lowered = {gid: 0.0 for gid in LOWER_GROUPS}
    # Drop the high motor groups until the fixed Z moment is near the axle.
    for _ in range(40):
        moments, masses = refresh(doc, raw)
        if moments["shell"][2] + moments["pend"][2] < 1.0:
            break
        best = None
        for gid in LOWER_GROUPS:
            names = MOTOR_MASS[gid][1]
            mz = group_moment_z(raw, names)
            if best is None or mz > best[0]:
                best = (mz, gid, names)
        if best is None or best[0] <= 0:
            break
        names = list(best[2])
        present = [doc.getObject(n) for n in names if doc.getObject(n) is not None]
        move_group(doc, names, 0, 0, -4.0)
        if any(not fits(obj, 108.0) for obj in present):
            move_group(doc, names, 0, 0, 4.0)
            print("stop lowering", best[1], flush=True)
            break
        lowered[best[1]] -= 4.0
        print("lower", best[1], "mz", round(best[0], 2), flush=True)
    log.append({"step": "lowered_high_motors", "dz_mm": lowered})

    # Push the swing straight out from the axle, along -Z, while it stays inside the shell.
    swing_names = [n for n in SWING if n != "SwingBalanceMass" and doc.getObject(n) is not None]
    swing_dz = 0.0
    for _ in range(40):
        move_group(doc, swing_names, 0, 0, -2.0)
        objs = [doc.getObject(n) for n in swing_names]
        if any(not fits(obj, LIMIT_R) for obj in objs):
            move_group(doc, swing_names, 0, 0, 2.0)
            break
        swing_dz -= 2.0
    log.append({"step": "swing_out", "dz_mm": swing_dz, "names": swing_names})

    moments, masses = refresh(doc, raw)
    mid = evaluate(moments, masses)
    print("AFTER MOVES", round(mid["left_deg"], 2), round(mid["right_deg"], 2), round(mid["accel_m_s2"], 3), flush=True)

    # A thin steel plate on the swing, far from the axle. Searched, then built once.
    fixed = [moments["shell"][i] + moments["pend"][i] for i in range(3)]
    swing = moments["swing"][:]
    best = None
    for grams in range(20, 221, 10):
        mp = grams / 1000.0
        vol = mp / 7.85e-6
        sx = 46.0
        sz = 8.0
        sy = vol / (sx * sz)
        if sy < 4 or sy > 36:
            continue
        for zp in range(-98, -69, 2):
            for yp in (8, 16, 24, 32):
                hx, hy, hz = sx / 2, sy / 2, sz / 2
                radius = 0.0
                for x in (-hx, hx):
                    for y in (yp - hy, yp + hy):
                        for z in (zp - hz, zp + hz):
                            radius = max(radius, math.sqrt(x * x + y * y + z * z))
                if radius > LIMIT_R:
                    continue
                trial_s = [swing[0], swing[1] + mp * yp, swing[2] + mp * zp]
                trial_m = {
                    "shell": masses["shell"],
                    "pend": masses["pend"],
                    "swing": masses["swing"] + mp,
                }
                trial_moments = {"shell": moments["shell"], "pend": moments["pend"], "swing": trial_s}
                score = evaluate(trial_moments, trial_m)
                left, right, acc = score["left_deg"], score["right_deg"], score["accel_m_s2"]
                gap = abs(abs(left) - right)
                err = abs(abs(left) - 50) + abs(right - 50) + gap + abs(acc - 0.80) * 40
                ok = 48 <= abs(left) <= 52 and 48 <= right <= 52 and gap <= 2.5 and 0.75 <= acc <= 0.85
                if best is None or (ok and not best["ok"]) or (ok == best["ok"] and err < best["err"]):
                    best = {
                        "ok": ok, "err": err, "grams": grams, "sx": sx, "sy": sy, "sz": sz,
                        "center": [0.0, yp, zp], "score": score,
                    }
    if best is None:
        raise SystemExit("no steel plate fit inside the shell")
    sx, sy, sz = best["sx"], best["sy"], best["sz"]
    cx, cy, cz = best["center"]
    box = Part.makeBox(sx, sy, sz, App.Vector(cx - sx / 2, cy - sy / 2, cz - sz / 2))
    plate = doc.addObject("Part::Feature", "SwingBalanceMass")
    plate.Shape = box
    plate.Label = "WS | steel balance mass"
    plate.purgeTouched()
    local = plate.getGlobalPlacement().inverse().multVec(App.Vector(cx, cy, cz))
    raw.append({
        "name": plate.Name, "label": plate.Label, "vol": sx * sy * sz,
        "com": [cx, cy, cz], "local": [local.x, local.y, local.z],
        "motor": None, "body": "swing", "mass_g": best["grams"],
    })
    parent = doc.getObject("WSDrive")
    if parent is not None and hasattr(parent, "Group"):
        parent.Group = list(parent.Group) + [plate]
    log.append({"step": "plate", "grams": best["grams"], "center_mm": best["center"], "size_mm": [sx, sy, sz]})
    print("PLATE", best["grams"], best["center"], "predicted",
          round(best["score"]["left_deg"], 2), round(best["score"]["right_deg"], 2),
          round(best["score"]["accel_m_s2"], 3), flush=True)

    plate_dz = 0.0
    # If the plate overshoots, walk it back toward the axle 1 mm at a time.
    for _ in range(30):
        moments, masses = refresh(doc, raw)
        now = evaluate(moments, masses)
        if 48 <= abs(now["left_deg"]) <= 52 and 48 <= now["right_deg"] <= 52 and abs(abs(now["left_deg"]) - now["right_deg"]) <= 2.5 and 0.75 <= now["accel_m_s2"] <= 0.85:
            break
        # Too much swing moment: move the plate toward the axle. Too little: outward, if it still fits.
        if abs(now["left_deg"]) > 52 or now["right_deg"] > 52 or now["accel_m_s2"] > 0.85:
            translate_world(plate, 0, 0, 2.0)
            plate_dz += 2.0
        elif not fits(plate, LIMIT_R):
            translate_world(plate, 0, 0, 2.0)
            plate_dz += 2.0
        else:
            translate_world(plate, 0, 0, -1.0)
            plate_dz -= 1.0
            if not fits(plate, LIMIT_R):
                translate_world(plate, 0, 0, 1.0)
                plate_dz += 1.0
                break
    log.append({"step": "plate_nudge", "dz_mm": plate_dz})

    moments, masses = refresh(doc, raw)
    final = evaluate(moments, masses)
    # One full re-read so the reported numbers are not only the cached centres.
    _raw2, moments2, masses2 = collect(doc)
    checked = evaluate(moments2, masses2)
    final = checked
    print("FINAL", round(final["left_deg"], 2), round(final["right_deg"], 2), round(final["accel_m_s2"], 3), flush=True)
    for obj in doc.Objects:
        if hasattr(obj, "purgeTouched"):
            obj.purgeTouched()
    doc.purgeTouched()
    doc.saveAs(out_fcstd)
    moved = {}
    for obj in doc.Objects:
        if not hasattr(obj, "Placement"):
            continue
        base_pos = obj.Placement.Base
        quat = obj.Placement.Rotation.Q
        now_place = [base_pos.x, base_pos.y, base_pos.z, quat[0], quat[1], quat[2], quat[3]]
        if before.get(obj.Name) != now_place:
            moved[obj.Name] = now_place
    report = {
        "source": src,
        "saved": out_fcstd,
        "sha256": hashlib.sha256(open(out_fcstd, "rb").read()).hexdigest(),
        "start": base,
        "final": final,
        "log": log,
        "placements": moved,
        "met": (
            48 <= abs(final["left_deg"]) <= 52
            and 48 <= final["right_deg"] <= 52
            and abs(abs(final["left_deg"]) - final["right_deg"]) <= 2.5
            and 0.75 <= final["accel_m_s2"] <= 0.85
        ),
    }
    with open(out_json, "w") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    print("MET" if report["met"] else "SHORT", out_json, flush=True)
    if not report["met"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
