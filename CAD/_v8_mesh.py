"""Check the v8 internal ring meshes with the 15T pinion and misses the motor shaft."""
import math
import sys
sys.path.append("/app/freecad/Mod/PartDesign")
sys.path.append("/home/cybersaemi/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/BallGen")
import ballgen6 as bg

class Bag:
    def __init__(self, **k):
        self.__dict__.update(k)

# Same stations the v8 document will use.
bag = Bag(
    arm_internal=1, arm_motor_x=25.9, motor_length=39.5, arm_gear_gap=3.1, arm_gear_width=3.2,
    arm_axis_y=-27.4, arm_axis_z=-23.350374729327154, arm_pinion_teeth=15, arm_gear_teeth=105,
    arm_module=0.8, arm_shaft_end=97.7, arm_pinion_phase=0.0, gear_backlash=0.2,
    side_stepper_position=34.7, shaft_round_length=5.5, shaft_flat_depth=0.5, shaft_bore_fit=0.15,
    motor_clearance=0.3,
)
p = bg.P(bag)
g = bg.arm_gear_geom(p)
print("cd", round(g["cd"], 3), "axis", round(math.hypot(g["y"], g["z"]), 3))
print("teeth", round(g["xg0"], 2), round(g["xg1"], 2), "web", round(g["web0"], 2), round(g["web1"], 2))
print("ra", round(g["ra"], 2), "rf", round(g["rf"], 2), "ro", round(g["ro"], 2))
face = bg.internal_gear_face(105, 0.8, 0.0, 0.05, 3.2)
print("face valid", face.isValid(), "area", round(face.Area, 1))
gear = bg.arm_gear(p, 1)
print("gear solids", len(gear.Solids), "vol", round(gear.Volume, 0), "valid", gear.isValid())
pin = bg.arm_pinion(p, 1)
print("pin vol", round(pin.Volume, 1))
period = 360.0 / 15
best = (1e9, 0.0)
for k in range(24):
    bag.arm_pinion_phase = k * period / 24
    s = bg.arm_pinion(bg.P(bag), 1)
    try:
        ov = s.common(gear).Volume
    except Exception:
        ov = 1e9
    if ov < best[0]:
        best = (ov, bag.arm_pinion_phase)
print("best phase", round(best[1], 3), "overlap", round(best[0], 4))
bag.arm_pinion_phase = best[1] + 1.5
bad = bg.arm_pinion(bg.P(bag), 1).common(gear).Volume
print("phase+1.5 overlap", round(bad, 2))
# motor-shaft stand-in must miss the diaphragm
shaft = bg.Part.makeCylinder(2.5, g["xg1"] - g["face"], bg.V(g["face"], g["y"], g["z"]), bg.V(1, 0, 0))
print("shaft vs gear", round(shaft.common(gear).Volume, 3))
print("done")
