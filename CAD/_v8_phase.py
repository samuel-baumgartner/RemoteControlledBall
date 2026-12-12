"""Find a pinion phase whose teeth clear the internal ring, and see what else the pinion hits."""
import sys

sys.stdout.reconfigure(line_buffering=True)
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import ballgen6 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v7.FCStd")
P = d.getObject("Params")


def add(name, typ, val):
    if name not in P.PropertiesList:
        P.addProperty(typ, name, "Arm drive", "")
    P.setExpression(name, None)
    setattr(P, name, val)


add("arm_internal", "App::PropertyInteger", 1)
add("arm_gear_teeth", "App::PropertyInteger", 105)
add("arm_gear_width", "App::PropertyLength", 3.2)
add("arm_gear_gap", "App::PropertyLength", 3.1)
add("arm_motor_x", "App::PropertyDistance", 25.9)
p = bg.P(P)
g = bg.arm_gear_geom(p)
teeth = bg._x_internal(g["zg"], g["m"], 0.0, g["xg0"], g["xg1"] - g["xg0"], p.gear_backlash / 4)
skirt = bg.xannulus(g["r_out"], g["ro"], g["xg1"] - 0.05, g["cap1"])
hub = bg.xcyl(8.0, g["xg0"], g["cap1"])
disc = bg.xannulus(0.0, g["r_out"] + 0.3, g["cap0"], g["cap1"])
P.arm_pinion_phase = 8.75
pin = bg.arm_pinion(bg.P(P), 1)


def common(a, b):
    try:
        return a.common(b).Volume
    except Exception as e:
        return f"err {e}"


print("at 8.75 teeth", common(pin, teeth), "skirt", common(pin, skirt),
      "hub", common(pin, hub), "disc", common(pin, disc))
best = None
for i in range(36):
    ph = i * 0.1
    P.arm_pinion_phase = ph
    pin = bg.arm_pinion(bg.P(P), 1)
    v = common(pin, teeth)
    print(f"phase {ph:.1f} {v}")
    if isinstance(v, float) and (best is None or v < best[0]):
        best = (v, ph)
print("best", best)
