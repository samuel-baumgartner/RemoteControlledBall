"""Select actual V4 stage operands from the sealed neutral bounds and pose graph."""
import os
from pathlib import Path
import re
import sys

from side_native import BASE, V4, WORK, doc, live_names, write
from assembly import read
from native_checks import E_PARK

# Include the cradle, two keeper fasteners and the keeper transfer.
CORE_COVER = ((-.10,-71.0,-178.0),(69.03,140.0,-5.59))
# Include the driver, gear puller and the right shoulder cassettes.
OUTBOARD_COVER = ((61.88,-85.0,-168.0),(132.0,70.0,57.0))

PREREQUISITES = {key: val for key,val in E_PARK.items() if not key.startswith("SideR")}
INCLUDE_UNCONDITIONALLY = {
    "InstalledPiece291","InstalledPiece292","SideRStator","SideRRotor",
    "FixtureHandle","FixtureMandrel","FixturePlatform",
}


def gap(a,b):
    return max(max(a[0][i] - b[1][i], b[0][i] - a[1][i]) for i in range(3))


def choose(region):
    base=doc(BASE)
    live = live_names(base)
    inventory=read(V4/"closed-body-inventory.json")["measurements"]
    assert live == inventory.keys(), (live-inventory.keys(),inventory.keys()-live)
    motion_pattern = re.compile(r"\b(?:" + "|".join(PREREQUISITES) + r")\b")
    parents={c["id"]:c["parent"] for c in base["components"]}
    variable_components={o["component"] for o in base["occurrences"]
                         if motion_pattern.search(str(o.get("expressed_moves",[])))}
    def moved_component(cid):
        while cid:
            if cid in variable_components:
                return True
            cid = parents[cid]
        return False
    station_change=set()
    for f in base["features"]:
        if f["type"]=="move" and motion_pattern.search(str(f.get("translate"))+str(f.get("angle"))):
            station_change.update(f["bodies"])
        if f.get("component") and moved_component(f["component"]):
            station_change.update(f.get("body_names",[]))
    # Flex spans can change shape and placement with the stage.
    station_change.update(n for n in live if n.startswith(("Pack ","Converter ")))
    included,excluded = {}, {}
    for name in sorted(live):
        metric=inventory[name]
        lo,hi=(metric["bbox"][key] for key in ("min","max"))
        if name.startswith("NominalShellEnvelope") or metric["volume_mm3"] < .0001:
            excluded[name]={"reason":"nonphysical envelope or origin reference"}
        elif name in station_change or name in INCLUDE_UNCONDITIONALLY:
            included[name]={"reason":"control-dependent, parked shell or fixture"}
        else:
            clearance=gap(region,(lo,hi))
            if clearance>.03:
                excluded[name]={"reason":"unchanged native world bounding box","gap_mm":clearance,
                                "world_bbox_mm":[lo,hi]}
            else:
                included[name]={"reason":"native world box touches the provisional service extent"}
    return {"stage_D_controls":PREREQUISITES,"region_mm":region,
            "selected":included,"excluded":excluded}


def export_station(station, part, count):
    from side_native import export
    from candidate import CANDIDATE
    model_path=Path(os.environ.get("SIDE_V5_NATIVE_MODEL",str(CANDIDATE)))
    scope = read(WORK/f"{station}-peer-selection.json")
    keys = sorted(scope["selected"])
    # Shells and gears have different complexity from prismatic stock.
    heavy = ("InstalledPiece291","InstalledPiece292","InstalledPiece224",
             "PitchRPart010","PitchRPart011","PitchRPart012",
             "AxialRightBayFrame","ConnectedTrialFrame")
    names = [name for name in keys if name not in heavy]
    groups = [(name,) for name in heavy if name in keys]
    groups.extend(tuple(names[i:i+8]) for i in range(0,len(names),8))
    import subprocess
    for i,group in enumerate(groups):
        if i%count!=part:
            continue
        print(station,group,flush=True)
        subprocess.run([sys.executable,str(__file__.replace("select_peers.py","side_native.py")),
                        "candidate-pose",str(model_path),station,
                        str(WORK/f"{station}-native-controls.json"),*group],
                       timeout=130,check=True)

if __name__=="__main__":
    stage=sys.argv[1]
    if len(sys.argv)>2:
        export_station(stage,int(sys.argv[2]),int(sys.argv[3]))
    else:
        area=CORE_COVER if stage=="motor" else OUTBOARD_COVER
        report=choose(area)
        write(WORK/f"{stage}-peer-selection.json",report)
        write(WORK/f"{stage}-native-controls.json",report["stage_D_controls"])
        print(stage,len(report["selected"]),len(report["excluded"]))
