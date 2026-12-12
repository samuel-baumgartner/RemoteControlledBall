"""Exact nominal OCCT witnesses. Pose sampling is diagnostic."""
import json
import os
from pathlib import Path
import sys

import FreeCAD as App
import Part

assert App.Version()[:3] == ["1","1","4"] and Part.OCC_VERSION == "7.8.1"

WORK = Path(os.environ["SC_RUNTIME"])
V = App.Vector
RIGHT = "AxialRightBayFrame"
LEFT = "ConnectedTrialFrame"
LID = "InstalledPiece218"
STATOR, ROTOR = "SideRStator", "SideRRotor"
PINION, GEAR, CAP, BEARING = "InstalledPiece220", "InstalledPiece224", "InstalledPiece226", "InstalledPiece067"
KEEPER = "SideRBottomKeeper"
BOTH = (STATOR, ROTOR)
FRAMES = (RIGHT, LEFT, LID)
RELAY = ("PitchRPart010", "PitchRPart011")
FASTENERS = ("SideRBottomKeeperM3_1", "SideRBottomKeeperM3_2")
PINION_PEERS = (ROTOR, STATOR, RIGHT, LEFT, LID, *RELAY, GEAR, CAP, BEARING)
ROTOR_PEERS = (STATOR, RIGHT, LEFT, LID, *RELAY, GEAR, CAP, BEARING, PINION)


def read(tag, name):
    shape = Part.read(str(WORK / tag / f"{name}.step"))
    assert not shape.isNull() and shape.Solids, name
    if name in (*BOTH, RIGHT, LID, KEEPER, *FASTENERS):
        assert shape.isValid() and len(shape.Solids) == 1, name
    return shape


def transformed(shape, xyz=(0, 0, 0), angle=0.0):
    result = shape.copy()
    if angle:
        result.rotate(V(6, -24.0887018289189, -26.7532137171862), V(0, 1, 0), angle)
    result.translate(V(*xyz))
    return result


def bounds(shape):
    b = shape.optimalBoundingBox(False, False)
    return [b.XMin, b.XMax, b.YMin, b.YMax, b.ZMin, b.ZMax]


def common(left, right):
    if not left.BoundBox.intersect(right.BoundBox):
        return 0.0
    return left.common(right).Volume


def sample(shapes, moving, peers, stations, preset=None):
    checks = []
    for label, xyz, angle in stations:
        collision = {}
        for n in moving:
            body = transformed(shapes[n], xyz, angle)
            for p in peers:
                obstacle = preset.get(p, shapes[p]) if preset else shapes[p]
                v = common(body, obstacle)
                if v > 2e-6:
                    collision[f"{n} × {p}"] = round(v, 8)
        checks.append({"pose": label, "shift_mm": xyz, "tilt_deg": angle, "common_mm3": collision})
    return checks


def line(axis, values, start=(0, 0, 0)):
    return [(value, tuple(x + (value if i == axis else 0) for i, x in enumerate(start)), 0)
            for value in values]


def run(action):
    if action == "first":
        plan = [
            ("V4 stator/shaft controls", BOTH, FRAMES,
             [("V4 axial", (-6.4,0,0), 0), ("V4 drop", (-8,0,-3), 0)], None),
            ("parallel packet at -5.4", BOTH, FRAMES,
             line(2, (0,-.1,-.5,-1,-2,-3,-5,-10,-20,-40,-120), (-5.4,0,0)), None),
            ("pitch packet at -5.4", BOTH, FRAMES,
             [(f"{z}/{a}",(-5.4,0,z),a) for z in (0,-1,-3,-6) for a in (-12,-8,-4,-2,2,4,8,12)], None),
            ("early bay with side stack fixed", (RIGHT, LID, PINION, *RELAY),
             (*BOTH, KEEPER, *FASTENERS), line(0, (0,.1,1,3,5,8.2,12,16)), None),
            ("gear outboard with SideR and pinion seated", (GEAR,), (PINION, ROTOR, RIGHT),
             line(0, (0,.05,.2,.5,1,3,6,10,14,20)), None),
            ("pinion outboard with shoulder removed", (PINION,), PINION_PEERS[:-3],
             line(0, (0,.1,.5,1,3,5,7,10,15,24,35)), None),
            ("pinion inboard with seated motor", (PINION,), PINION_PEERS,
             line(0, (0,-.1,-1,-3,-5,-8.2)), None),
            ("shaft outboard with shoulder and pinion removed", (ROTOR,), ROTOR_PEERS[:-4],
             line(0, (0,.1,.5,1,3,6,10,14,20,28,35,70)), None),
            ("shaft inboard separately", (ROTOR,), ROTOR_PEERS,
             line(0, (0,-.1,-1,-3,-5.4,-8.2,-20,-25)), None),
            ("stator only -5.4 then drop", (STATOR,), (*FRAMES, *RELAY),
             line(2, (0,-.1,-.5,-1,-2,-3,-5,-10,-20,-40,-120),(-5.4,0,0)), None),
        ]
    else:
        raise ValueError(action)
    if len(sys.argv) > 2:
        cases = {int(value) for value in sys.argv[2:]}
        plan = [row for i, row in enumerate(plan) if i in cases]
        action += "-" + "-".join(sys.argv[2:])
    shapes = {}
    results = {}
    for label, moving, peers, stations, preset in plan:
        print(label, flush=True)
        for name in (*moving, *peers):
            if name not in shapes:
                shapes[name] = read("installed", name)
        results[label] = sample(shapes, moving, peers, stations, preset)
        (WORK / f"{action}.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    run(sys.argv[1])
