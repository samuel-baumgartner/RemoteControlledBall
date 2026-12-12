"""Audit newly reordered CapR and right Hand release steps."""
import json

from explore import WORK, CAP, RIGHT, V, transformed, common, bounds
from sweep import Scene, leg, evaluate_pair, cover_bounds, space
from staging import PRE_SHOULDER

JAWS=("HandRUpperJaw","HandRUpperJawM12_1","HandRUpperJawM12_2")
CAP_SCREWS=("CapRServiceScrewLower","CapRServiceScrewUpper")
JAW_STROKE=.30
JAW_SCREW_STROKE=2.90
JAW_PARK=20
SCREW_PARK=55


def run():
    scene=Scene("outboard")
    out=WORK/"shoulder-prep.json"
    result={}
    cap=scene.placed(CAP,(24,0,0))
    result["wrong_cap_screws_left_under_cap"]={}
    for name in CAP_SCREWS:
        screw=scene.placed(name,(12,0,-120))
        result["wrong_cap_screws_left_under_cap"][name]=evaluate_pair(
            screw,(0,0,120),cap,cover_bounds(space(bounds(screw)),(0,0,120)),space(bounds(cap)))
    result["stock_jaw_direct_radial_failure"]={
        "pose_Y_mm":.1,
        "peer":"HandRPart018",
        "exact_common_mm3":common(scene.placed(JAWS[0],(0,.1,0)),scene.placed("HandRPart018")),
    }
    out.write_text(json.dumps(result,indent=2)+"\n")
    # The stub and both output shafts must be staged before the CapR screws move.
    cap_peers={n:q for n,q in PRE_SHOULDER.items() if n not in (CAP,"InstalledPiece224",*CAP_SCREWS)}
    result["cap_screws_park"]=[]
    for name in CAP_SCREWS:
        result["cap_screws_park"].append(leg(scene,name,scene.placed(name,(12,0,-120)),
                                              (0,SCREW_PARK,0),set(CAP_SCREWS),cap_peers))
    out.write_text(json.dumps(result,indent=2)+"\n")
    jaw_preset={n:q for n,q in PRE_SHOULDER.items()
                if n.startswith("ShoulderRCoupling") and "Screw" not in n}
    result["hand_jaw"]=[]
    # Exact named supports, followed by the tool and shaft routes from the pinned V92 version.
    cases=[
        ("remove both screws",JAWS[1:],(0,0,0),(JAW_SCREW_STROKE,0,0),{}),
        ("park both screws",JAWS[1:],(JAW_SCREW_STROKE,0,0),(0,JAW_PARK,0),{}),
        ("release jaw axially",JAWS[:1],(0,0,0),(JAW_STROKE,0,0),
         {n:(JAW_SCREW_STROKE,JAW_PARK,0) for n in JAWS[1:]}),
        ("escort jaw sideways",JAWS[:1],(JAW_STROKE,0,0),(0,JAW_PARK,0),
         {n:(JAW_SCREW_STROKE,JAW_PARK,0) for n in JAWS[1:]}),
    ]
    for stage,names,start,delta,staged in cases:
        for name in names:
            row=leg(scene,name,scene.placed(name,start),delta,set(names),jaw_preset | staged)
            result["hand_jaw"].append({"stage":stage,**row})
            out.write_text(json.dumps(result,indent=2)+"\n")
            print(stage,name,row["guaranteed_complete"],flush=True)


if __name__=="__main__":
    run()
