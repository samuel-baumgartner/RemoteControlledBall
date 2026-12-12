"""Prototype a connected right-frame shaft bypass while retaining the case lobe."""
import json
import sys

from explore import (WORK, RIGHT, ROTOR, STATOR, LID, PINION, CAP, GEAR, RELAY, V, Part,
                     transformed, read, common, bounds)

AXIS_Y = -24.0887018289189
AXIS_Z = -26.7532137171862
STROKE_X = -5.25
STROKE_Z = -120.0
CUT_LIMITS = ((42.5, AXIS_Y-2.7, -150.0),(64.0, AXIS_Y+2.7, AXIS_Z-2.30))
WEBS = {
    "upper": (
        ((54.0,-32,-35.5),(58.5,-28,-16.4)),
        ((54.0,-20.5,-35.5),(58.5,-16.5,-16.4)),
        ((54.0,-32,-23.6),(58.5,-16.5,-16.4))),
    "outer": (
        ((53.0,-36.0,-40.5),(68.4,-31.0,-34.0)),
        ((53.0,-17.0,-40.5),(68.4,-12.0,-34.0)),
        ((64.2,-36.0,-40.5),(68.4,-12.0,-34.0))),
}


def box(lo, hi):
    return Part.makeBox(*(b-a for a,b in zip(lo,hi,strict=True)), V(*lo))


def record(s):
    return {"volume_mm3":s.Volume,"bounds_mm":bounds(s),"valid":s.isValid(),"solids":len(s.Solids)}


def trial(key):
    frame = read("installed", RIGHT)
    cut_tool = box(*CUT_LIMITS)
    pieces = frame.cut(cut_tool).removeSplitter()
    assert pieces.isValid() and len(pieces.Solids) == 2
    arms = [box(*region) for region in WEBS[key]]
    join = arms[0].fuse(arms[1:]).removeSplitter()
    assert join.isValid() and len(join.Solids) == 1
    reactions = [common(join, piece) for piece in pieces.Solids]
    connected = pieces.fuse(join).removeSplitter()
    assert connected.isValid() and len(connected.Solids) == 1, (key, reactions)
    addition = join.cut(frame).removeSplitter()
    relief = frame.cut(connected).removeSplitter()
    print(key, "root overlaps", reactions, "added", addition.Volume, "removed", relief.Volume, flush=True)
    result = {"stock":record(frame), "candidate":record(connected), "reactions_mm3":reactions,
              "relief":record(relief), "added":record(addition), "peers":{}}
    join.exportStep(str(WORK / (key + "-web.step")))
    cut_tool.exportStep(str(WORK / (key + "-cutter.step")))
    connected.exportStep(str(WORK / (key + "-frame.step")))
    connected.exportBrep(str(WORK / (key + "-frame.brep")))
    path = WORK / (key + "-web-probe.json")
    path.write_text(json.dumps(result, indent=2)+"\n")
    references = {}
    for p in (WORK / "installed").glob("export-*.json"):
        references.update(json.loads(p.read_text())["bodies"])
    box_ = bounds(addition)
    for name in (STATOR,ROTOR,LID,PINION,*RELAY,CAP,GEAR):
        ref = references[name]["metrics"]["bbox"]
        gap = max(max(ref["min"][i] - box_[2*i+1], box_[2*i] - ref["max"][i]) for i in range(3))
        volume = 0.0 if gap > .02 else common(addition, read("installed",name))
        result["peers"][name] = {"common_mm3":volume, "AABB_gap_mm":gap}
        print(key, name, volume, flush=True)
        path.write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    trial(sys.argv[1])
