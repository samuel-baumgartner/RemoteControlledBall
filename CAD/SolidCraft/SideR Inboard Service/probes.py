"""Small pairwise probes for immediate design decisions."""
import json
import sys

from explore import (WORK, RIGHT, LEFT, LID, STATOR, ROTOR, PINION, GEAR, CAP, KEEPER, FASTENERS,
                     RELAY, read, sample, line, bounds, common, transformed)

SCENARIOS = {
    "bay": [(RIGHT, STATOR, 0, [0,.1,1,3,5,8.2,12,16]),
            (RIGHT, ROTOR, 0, [0,.1,1,3,5,8.2,12,16]),
            (RIGHT, KEEPER, 0, [0,.1,1,3,5,8.2,12,16]),
            (PINION, ROTOR, 0, [0,.1,1,3,5,8.2,12,16])],
    "outboard": [(PINION, RIGHT, 0, [0,.1,1,3,5,8.2,12,16,35]),
                 (ROTOR, RIGHT, 0, [0,.1,1,3,5,8.2,12,16,35,70]),
                 (PINION, ROTOR, 0, [0,.1,-.1,-1,-3,-6,-8.2])],
    "case": [(STATOR, RIGHT, 0, [0,-2,-4,-5.4,-5.46,-5.47,-5.48,-6.4]),
             (STATOR, LID, 0, [0,-2,-4,-5.4,-6.4]),
             (STATOR, RIGHT, 2, [0,-.1,-.5,-1,-2,-3,-5,-10,-20,-40,-120]),
             (STATOR, LID, 2, [0,-.1,-.5,-1,-2,-3,-5,-10,-20,-40,-120])],
    "separate": [(ROTOR, STATOR, 0, [0,.1,1,3,12,-.1,-1,-3,-5.4,-20]),
                 (ROTOR, PINION, 0, [0,.1,1,3,6,8,12,20,40]),
                 (STATOR, RIGHT, 0, [0,.1,1,3,12,20,40])],
    "gear": [(GEAR, PINION, 0, [0,.1,1,3,6,10,14,20]),
             (CAP, PINION, 0, [0,.1,1,3,6,10,14,24])],
}

def probe(mode):
    shapes = {}
    records = []
    for moving, peer, axis, values in SCENARIOS[mode]:
        for name in (moving, peer):
            if name not in shapes:
                shapes[name] = read("installed", name)
        start = (-5.4,0,0) if mode == "case" and axis == 2 else (0,0,0)
        for pose in line(axis, values, start):
            row, = sample(shapes, (moving,), (peer,), [pose])
            rec = {"pair": [moving, peer], **row}
            records.append(rec)
            (WORK / ("probe-" + mode + ".json")).write_text(json.dumps(records, indent=2) + "\n")
            print(mode, moving, peer, pose[1], row["common_mm3"], flush=True)

if __name__ == "__main__":
    probe(sys.argv[1])
