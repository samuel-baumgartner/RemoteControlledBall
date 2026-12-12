"""Bound the new E placements and added web against every subsequent translated packet."""
from pathlib import Path
import sys

from side_native import BASE, V4, WORK, doc, write
from assembly import read

STAGES = {
    "F": ((1685,(0,0,-16)), (1686,(0,0,55))),
    "G": ((1687,(0,60,0)), (1688,(0,0,-20)), (1689,(0,0,6)),
          (1690,(0,2.2,0)), (1689,(0,0,74))),
    "H": ((1526,(0,3.6,0)), (1525,(0,110,0))),
}


def gap(a,b):
    return max(max(a[0][i]-b[1][i],b[0][i]-a[1][i]) for i in range(3))


def swept(b,start,delta):
    return [tuple(a+t+min(0,d) for a,t,d in zip(b["min"],start,delta,strict=True)),
            tuple(a+t+max(0,d) for a,t,d in zip(b["max"],start,delta,strict=True))]


def run():
    base=doc(BASE)
    rows={r["id"]:r for r in base["features"]}
    inv=read(V4/"closed-body-inventory.json")["measurements"]
    frame=read(WORK/"inboard-frame.json")
    bb=frame["added"]["bounds_mm"]
    stationary={
        "stepped added stock":[bb[::2],bb[1::2]],
        "parked SideR with tools":[(.2,-71,-179),(65.8,-26.4,-125.60)],
        "alternate outside bench SideR with tools":[(110.2,-71,-179),(175.8,-26.4,-125.60)],
    }
    case={}
    for stage,steps in STAGES.items():
        pose={}
        checks=[]
        for fid,delta in steps:
            row=rows[fid]
            for name in row["bodies"]:
                p=pose.get(name,(0,0,0))
                cover=swept(inv[name]["bbox"],p,delta)
                result={other:gap(cover,bounds) for other,bounds in stationary.items()}
                assert min(result.values())> .002,(stage,fid,name,result)
                checks.append({"body":name,"relative_move_feature":fid,"axis_gap_mm":result})
                pose[name]=tuple(a+b for a,b in zip(p,delta,strict=True))
        case[stage]={"entries":checks,"minimum_cover_gap_mm":min(
            gap for x in checks for gap in x["axis_gap_mm"].values())}
    write(WORK/"downstream-V5-delta-bounds.json",{
        "basis":"Exact native V4 world boxes for inherited translated stock and conservative V5 terminal boxes.",
        "stationary":stationary,"stages":case,"covers_both_directions":True,
    })


if __name__=="__main__":
    run()
