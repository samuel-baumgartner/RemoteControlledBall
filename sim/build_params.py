"""Builds sim/params.js (mass model of Ball v2) from the CAD export and slicer masses.

Inputs:
  _cad_raw.json      volume, centre of mass and inertia (mm, mm^5) per FreeCAD object, shell_angle 0, shift 0
  sliced_masses.json grams per printed STL: PrusaSlicer re-slice with the real profile (from
                     CAD/print_ready_v2/1.3mf), supports and brim off
Run: python3 sim/build_params.py
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
raw = json.load(open(os.path.join(HERE, "_cad_raw.json")))


SLICED = json.load(open(os.path.join(HERE, "sliced_masses.json")))


def sliced(name):
    return SLICED[name]


# (CAD object, body, mass source, note). Mass source: STL name (sliced PETG) or grams.
PARTS = [
    ("ShellRightJ", "shell", "shell_right", "shell half + ring gear"),
    ("ShellLeftJ", "shell", "shell_left", "shell half"),
    ("GPoleAdapterR", "shell", "pole_adapter_right", "608 adapter"),
    ("GPoleAdapterL", "shell", "pole_adapter_left", "608 adapter"),
    ("PoleBearingR", "shell", 6.0, "608 outer ring + half balls"),
    ("PoleBearingL", "shell", 6.0, "608 outer ring + half balls"),
    ("PoleBearingR", "pend", 6.0, "608 inner ring + half balls"),
    ("PoleBearingL", "pend", 6.0, "608 inner ring + half balls"),
    ("PendulumFrame", "pend", "pendulum_frame", "frame"),
    ("CapR", "pend", "cap_right", "cap"),
    ("CapL", "pend", "cap_left", "cap"),
    ("GSideExtR", "pend", "shaft_extension_right", "shaft extension"),
    ("GSideExtL", "pend", "shaft_extension_left", "shaft extension"),
    ("GArmR", "pend", "arm_right", "arm"),
    ("GArmL", "pend", "arm_left", "arm"),
    ("MainGear", "pend", "main_pinion_gear", "16T pinion"),
    ("GSwitchHolderA", "pend", "switch_holder_A", "switch holder"),
    ("GSwitchHolderB", "pend", "switch_holder_B", "switch holder"),
    ("GFree_steck", "pend", "esp_adapter", "ESP adapter"),
    ("MainMotor", "pend", 280.0, "NEMA17 main drive"),
    ("SideMotorR", "pend", 280.0, "NEMA17 side"),
    ("SideMotorL", "pend", 280.0, "NEMA17 side"),
    ("GBoard_cnc", "pend", 40.0, "CNC shield V3 + 4x A4988 + heatsinks"),
    ("GBoard_steck", "pend", 13.0, "NodeMCU ESP8266 (10 g) + GY-521 MPU6050 (3 g)"),
    ("GBoard_stepdown", "pend", 15.0, "step-down module"),
    ("GSwitchA", "pend", 1.0, "end-stop button"),
    ("GSwitchB", "pend", 1.0, "end-stop button"),
    ("PendulumFrame", "pend", 40.0, "wires, Dupont leads, screws"),
    ("BatteryCase", "carriage", "carriage", "carriage / battery case"),
    ("WSGearPrint", "carriage", "weightshift_gear_15T", "15T pinion"),
    ("GStriker", "carriage", "endstop_striker", "end-stop striker"),
    ("Battery", "carriage", 80.0, "LiPo 75x30x17.5 (about 80 g)"),
    ("WSMotor", "carriage", 280.0, "NEMA17 weight shift"),
]


def body(parts):
    m = sum(p["m"] for p in parts)
    c = sum(p["m"] * np.array(p["c"]) for p in parts) / m
    I = np.zeros((3, 3))
    for p in parts:
        r = np.array(p["c"]) - c
        I += p["I"] + p["m"] * (r @ r * np.eye(3) - np.outer(r, r))
    return m, c, I


bodies = {"shell": [], "pend": [], "carriage": []}
table = []
for obj, b, src, note in PARTS:
    o = raw[obj]
    m_g = sliced(src) if isinstance(src, str) else src
    k = m_g * 1e-3 / o["Vs"]  # kg per mm^3, uniform over the solid
    I = np.array(o["I"]) * k * 1e-6  # kg m^2 about the part's own COM
    c = np.array(o["com"]) * 1e-3
    bodies[b].append({"m": m_g * 1e-3, "c": c, "I": I})
    table.append({"part": obj, "body": b, "g": round(m_g, 1), "note": note,
                  "src": "sliced PETG" if isinstance(src, str) else "estimate"})

out = {}
for b, parts in bodies.items():
    m, c, I = body(parts)
    out[b] = {"m": m, "c": c.tolist(), "I": I.tolist()}
    print(f"{b:9s} m={m*1e3:7.1f} g  com=({c[0]*1e3:6.1f},{c[1]*1e3:6.1f},{c[2]*1e3:6.1f}) mm  "
          f"Idiag=({I[0,0]*1e6:7.0f},{I[1,1]*1e6:7.0f},{I[2,2]*1e6:7.0f}) kg mm^2")

# Shell COM must sit on the axle for the shell to be a rotor; the ring gear and seam put it slightly off.
mp, cp = out["pend"]["m"] + out["carriage"]["m"], (
    out["pend"]["m"] * np.array(out["pend"]["c"]) + out["carriage"]["m"] * np.array(out["carriage"]["c"])
) / (out["pend"]["m"] + out["carriage"]["m"])
mt = mp + out["shell"]["m"]
print(f"total {mt*1e3:.0f} g; pendulum+carriage COM {np.round(cp*1e3,1)} mm "
      f"(depth below axle {-cp[2]*1e3:.1f} mm, distance {np.hypot(cp[1], cp[2])*1e3:.1f} mm)")

params = {
    "source": "CAD/Ball_ringgear_v2.FCStd + PrusaSlicer re-slice (PETG 1.27, 2 perimeters, 15 % infill)",
    "R": 0.0975,                  # shell outer radius [m]
    "gear": 60 / 16,              # ring gear 60T / pinion 16T
    "stepsPerRev": 200,
    # 17HS4401S datasheet (Handson Technology): 1.7 A, 1.5 ohm, 2.8 mH, 43 N cm (two phases on), 54 g cm^2
    "motor": {"model": "17HS4401S", "holdTorque": 0.43, "ratedCurrent": 1.7, "R": 1.5, "L": 2.8e-3,
              "detent": 0.022, "mass": 0.28},
    "rotorInertia": 54e-7,
    "stepperDamping": 0.01,       # N m s / rad at the rotor (back-EMF + friction, damping ratio ~0.06)
    "wsPitchRadius": 0.0075,      # 15T module 1
    "wsMmPerStep": 15 * np.pi / 200,
    "wsTravelSteps": 181,
    "wsMarginSteps": 4,
    "imuPos": raw["GBoard_steck"]["com"],
    "shell": out["shell"],
    "pend": out["pend"],
    "carriage": out["carriage"],
    "parts": table,
    # bounding boxes for the drawings: [body, label, xmin, xmax, ymin, ymax, zmin, zmax] in m
    "draw": [[b, lab] + [v * 1e-3 for v in raw[o]["bb"]] for o, b, lab in [
        ("PendulumFrame", "pend", "frame"),
        ("SideMotorR", "pend", "side motor"),
        ("SideMotorL", "pend", "side motor"),
        ("MainMotor", "pend", "main motor"),
        ("GBoard_cnc", "pend", "CNC shield"),
        ("GBoard_stepdown", "pend", "step-down"),
        ("GBoard_steck", "pend", "ESP"),
        ("Battery", "carriage", "battery"),
        ("WSMotor", "carriage", "weight motor"),
    ]],
}
params["imuPos"] = [x * 1e-3 for x in params["imuPos"]]
js = "// Generated by build_params.py - do not edit by hand.\n(function (root) {\n  const P = " + \
    json.dumps(params, indent=1) + \
    ";\n  if (typeof module !== \"undefined\") module.exports = P;\n  else root.BALL_PARAMS = P;\n})(this);\n"
open(os.path.join(HERE, "params.js"), "w").write(js)
print("wrote sim/params.js")
