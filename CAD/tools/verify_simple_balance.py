"""Independent nominal COM/lean check of the exact simplified V7/V8 natives.

Run on AWS with the shared CAD runner, after the pinned candidates have been
copied into that job. This predicts static equilibrium from the current typed
BOM. Printed densities and wire COM are estimates; physical trim is required.
"""
import ast
import hashlib
import json
import math
import os
from pathlib import Path

import FreeCAD as App

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ["REMOTE_OUTPUT_DIR"])
V = App.Vector
records = []


def center(shape):
    volume = sum(s.Volume for s in shape.Solids)
    if volume <= 0:
        raise ValueError("Non-positive physical volume")
    return sum((s.CenterOfMass * s.Volume for s in shape.Solids), V()) / volume


versions = sorted({int(v) for v in os.environ.get("CAD_VERIFY_VERSIONS", "7,8").split(",")} & {7, 8})
assert versions, "Choose at least one balanced version"
for version in versions:
    file = ROOT / f"Ball_v{version}.FCStd"
    doc = App.openDocument(str(file))
    assert all(abs(getattr(doc.Motion, n).Value) < 1e-8 for n in ("swing", "arm_angle_l", "arm_angle_r"))
    contract = {}
    module = type(doc.getObject("GArmR").Proxy).__module__
    allowed = {f"ballgen{version}_simple": "simple", f"ballgen{version}_layout": "layout",
               f"ballgen{version}_integral": "integral", f"ballgen{version}_practical": "practical"}
    assert module in allowed, "Unsupported mass contract: " + module
    revision = allowed[module]
    for node in ast.parse((ROOT / f"_v{version}_{revision}.py").read_text()).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ("PRINTED", "HARDWARE"):
                    contract[target.id] = set(ast.literal_eval(node.value))
    physical = contract["PRINTED"] | contract["HARDWARE"]
    if revision in {"layout", "integral", "practical"}:
        assert not physical & {"GBallast", "GTrimCoins", "GTrimCassette", "GTrimCover", "GBalancePod", "GBalanceCover"}, "Layout still adds fixed ballast"
        assert abs(float(doc.Params.motor_shaft_length) - 23.5) < 1e-8, "Layout changed the stock motor shaft"
    hardware = {"MainMotor": .280, "SideMotorR": .280, "SideMotorL": .280,
                "WSMotor": .280, "Battery": .080, "GBoard_cnc": .040,
                "GBoard_steck": .013, "GBoard_stepdown": .015,
                "PoleBearingR": .012, "PoleBearingL": .012,
                "GSwitchA": .001, "GSwitchB": .001, "GXT60": .015}
    sliced = json.loads((ROOT.parent / "sim/sliced_masses.json").read_text())
    hardware.update(ShellRightJ=sliced["shell_right"] / 1000,
                    ShellLeftJ=sliced["shell_left"] / 1000)
    moments = {"fixed": V(), "moving": V()}
    masses = {"fixed": 0., "moving": 0.}
    parts = []
    centers = {}
    for name in sorted(physical):
        obj = doc.getObject(name)
        shape = obj.Shape.copy()
        shape.Placement = obj.getGlobalPlacement() * obj.Placement.inverse() * shape.Placement
        c = centers[name] = center(shape)
        moving = name in {"BatteryCase", "WSMotor", "WSGearPrint", "GCoins", "GWSMotorKeeper"} or name.startswith("GCoinRetainer")
        group = "moving" if moving else "fixed"
        density = .553 if name == "PendulumFrame" else .92 if name == "BatteryCase" else .734 if name.startswith("Cap") else .85
        if name in hardware:
            mass = hardware[name]
        elif name in contract["HARDWARE"]:
            # Only the explicitly declared Swiss coin compounds may use this
            # rule; do not misclassify new printed retainers as steel hardware.
            assert name in {"GCoins", "GBallast", "GTrimCoins"}, "Unmapped hardware: " + name
            # Identify the stock coin independently from the actual saved solid
            # volumes: the new fixed cassette may use denser20Rp while the
            # existing moving banks retain10Rp. Never silently count both3g.
            mass = 0.
            for solid in shape.Solids:
                candidates = [(d, t, m) for d, t, m in ((19.15, 1.45, .003), (21.05, 1.65, .004))
                              if abs(solid.Volume - math.pi * d*d/4*t) <= 1e-5]
                assert len(candidates) == 1, "Unknown physical coin geometry: " + name
                mass += candidates[0][2]
        else:
            mass = density * shape.Volume / 1e6
        moments[group] += c * mass
        masses[group] += mass
        parts.append({"part": name, "mass_kg": mass, "center_mm": list(c), "group": group})
    for group, name, mass in (("fixed", "PendulumFrame", .035), ("moving", "WSMotor", .005)):
        moments[group] += centers[name] * mass
        masses[group] += mass
    f, a = moments["fixed"], moments["moving"]
    if revision in {"layout", "integral", "practical"}:
        assert abs(centers["MainMotor"].x) < .02, "Main motor is not physically centered"
        assert len(doc.GCoins.Shape.Solids) == 32, "The existing moving coin banks changed"
    limit_pos = doc.Params.swing_max.Value
    limit_neg = doc.Params.swing_max_neg.Value
    samples = []
    for i in range(7201):
        angle = -limit_neg + (limit_pos + limit_neg) * i / 7200
        t = math.radians(angle)
        x = f.x + a.x * math.cos(t) - a.z * math.sin(t)
        z = f.z + a.x * math.sin(t) + a.z * math.cos(t)
        lean = math.degrees(math.atan2(x, math.hypot(f.y + a.y, z)))
        samples.append((lean, angle))
    low, high = min(samples), max(samples)
    difference = abs(low[0] + high[0])
    row = {"version": version, "candidate_sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
           "generator_module": module, "revision": revision,
           "moments_kg_mm": {k: list(v) for k, v in moments.items()}, "masses_kg": masses,
           "negative_max": {"lean_deg": low[0], "swing_deg": low[1]},
           "positive_max": {"lean_deg": high[0], "swing_deg": high[1]},
           "extrema_difference_deg": difference, "sample_count": len(samples), "parts": parts}
    records.append(row)
    App.closeDocument(doc.Name)
(OUT / "parent_balance_report.json").write_text(json.dumps({
    "ready": all(r["extrema_difference_deg"] <= .25 for r in records), "models": records,
    "nominal_extrema_tolerance_deg": .25,
    "assumptions": "Estimated printed densities: frame .553, carriage .92, caps .734, other .85 g/cm3. Motors280g, battery80g, CNC40g, ESP13g, stepdown15g, full bearings12g each, switches1g each, XT60 15g; fixed wiring35g at frame COM and WS lead5g at motor COM. Includes both actual saved shell COMs with existing V2 sliced masses: right202.12g, left165.66g. Stock coin mass identified from actual solid geometry: 10Rp19.15x1.45mm/3g or20Rp21.05x1.65mm/4g (SNB). Free pitch equilibration at saved neutral shell pose. Final physical balance must be checked with actual printed parts, shell and wiring fitted.",
    "coin_specification_source": "https://www.snb.ch/en/the-snb/mandates-goals/cash/coins"
}, indent=2)+"\n")
assert all(r["extrema_difference_deg"] <= .25 for r in records), "Nominal left/right lean is not balanced"
print("Independent whole-ball lean extrema match within0.25 degrees for " + ", ".join("V"+str(v) for v in versions) + ".", flush=True)
