"""Assemble the CLI script: drive_v3 steps + colours by drive chain + interference + measure."""
import json, sys
cmds = json.load(open('drive_v3.json'))
meta = json.load(open('drive_v3_meta.json'))
names = [m['body'] for m in meta]
def grp(pred): return [n for n in names if pred(n)]
groups = [
 ("#b3261e", 1.0, grp(lambda n: n.startswith("Hand_") and "_motor_" in n)),
 ("#e8584d", 1.0, grp(lambda n: n.startswith("Hand_") and "_motor_" not in n)),
 ("#1d4fb8", 1.0, grp(lambda n: n.startswith("Pitch_") and "_motor_" in n)),
 ("#5b8ef0", 1.0, grp(lambda n: n.startswith("Pitch_") and "_motor_" not in n)),
 ("#1f7a3a", 1.0, grp(lambda n: n.startswith("Shoulder_") and "_motor_" in n)),
 ("#52b86a", 1.0, grp(lambda n: (n.startswith("Shoulder_") and "_motor_" not in n) or n.startswith("M3x3_set_screw_sleeve"))),
 ("#b8890a", 1.0, ["Main_motor_39mm"]),
 ("#f4c20d", 1.0, ["Main_motor_shaft", "Main_coupler_5-5_D14L25", "Main_extension_rod_5x21.7", "Main_pinion_13T_m2"]),
 ("#7d8794", 0.22, grp(lambda n: n.startswith(("Drive_bulkhead", "Side_bearing_plate", "Main_motor_bracket")))),
 ("#5a6068", 1.0, grp(lambda n: n.startswith(("Bearing_", "M3x", "M3_insert")) and not n.startswith("M3x3_set"))),
 ("#46505e", 1.0, ["Battery_front_low", "Driver_boards_2_front_low_below_main", "XT60_pair", "Step_down", "Steck_controller"]),
]
seen = [n for _, _, b in groups for n in b]
missing = set(names) - set(seen); dup = {n for n in seen if seen.count(n) > 1}
assert not missing and not dup, (missing, dup)
for c, o, b in groups:
    cmds.append(dict(command="appearance.assign", params=dict(bodies=b, color=c, opacity=o)))
json.dump(groups, open('colors_v3.json', 'w'), indent=1)
check = [dict(command="inspect.interference", params=dict(budget_s=1500)),
         dict(command="inspect.measure", params=dict(summary=True))]
json.dump(cmds + check, open(sys.argv[1], 'w'))
print(len(cmds) + 2, 'steps')
