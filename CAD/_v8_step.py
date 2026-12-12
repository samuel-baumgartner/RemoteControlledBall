"""Build the V8 ring one piece at a time so a crash shows which piece failed."""
import faulthandler
import sys

faulthandler.enable()
sys.stdout.reconfigure(line_buffering=True)

sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import FreeCAD as App
import ballgen6 as bg

ROOT = "/home/cybersaemi/projects/RemoteControlledBall/CAD/"
d = App.openDocument(ROOT + "Ball_v7.FCStd")
P = d.getObject("Params")


def add(name, typ, doc, val):
    if name not in P.PropertiesList:
        P.addProperty(typ, name, "Arm drive", doc)
    P.setExpression(name, None)
    setattr(P, name, val)


add("arm_internal", "App::PropertyInteger", "1: pinion runs inside the arm ring", 1)
add("arm_gear_teeth", "App::PropertyInteger", "Internal ring teeth", 105)
add("arm_gear_width", "App::PropertyLength", "Arm gear face width", 3.2)
add("arm_gear_gap", "App::PropertyLength", "Gap from the motor face to the ring", 3.1)
add("arm_motor_x", "App::PropertyDistance", "Inboard face of the right side motor", 25.9)
p = bg.P(P)
g = bg.arm_gear_geom(p)
print("geom", {k: round(g[k], 2) if isinstance(g[k], float) else g[k] for k in g})


def show(name, s):
    print(name, "vol", round(s.Volume, 1), "valid", s.isValid(), "solids", len(s.Solids),
          "null", s.isNull())


print("building teeth")
teeth = bg._x_internal(g["zg"], g["m"], 0.0, g["xg0"], g["xg1"] - g["xg0"], p.gear_backlash / 4)
show("teeth", teeth)
skirt = bg.xannulus(g["r_out"], g["ro"], g["xg1"] - 0.05, g["cap1"])
show("skirt", skirt)
hub = bg.xcyl(8.0, g["xg0"], g["cap1"])
show("hub", hub)
disc = bg.xannulus(0.0, g["r_out"] + 0.3, g["cap0"], g["cap1"])
show("disc", disc)
shaft = bg.arm_output_shaft(p, g)
show("shaft", shaft)
print("fusing")
gear = bg.fuse([teeth, skirt, hub, disc, shaft])
show("gear", gear)
pin = bg.arm_pinion(bg.P(P), 1)
show("pin", pin)
try:
    ov = pin.common(gear).Volume
except Exception as e:
    ov = f"err {e}"
print("overlap", ov)
print("step done")
