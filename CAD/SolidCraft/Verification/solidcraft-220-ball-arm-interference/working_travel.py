"""Try guarded coverage of the historical source travel, retaining every open cell."""
from collections import Counter, deque
import sys

from native_scope import MODEL
from current import WORK, digest, write
from motion import Case, GUARD
from geometry_check import bounds

from envelopes import sweep


def axis_boxes(case,cell):
    """Use interval swept AABBs in the source reference frame."""
    result=[]
    for obj,moves in zip(case.obj,case.moves,strict=True):
        limits = bounds(obj)
        for _,p,a,cs in moves:
            lo = sum(min(c*x,c*y) for c,(x,y) in zip(cs,cell,strict=True))
            hi = sum(max(c*x,c*y) for c,(x,y) in zip(cs,cell,strict=True))
            if lo or hi:
                limits = sweep(limits,p,a,(lo,hi))
        result.append(limits)
    return result


def axis_gap(boxes):
    a,b = boxes
    return max(max(x-v,u-y) for x,y,u,v in zip(*a,*b,strict=True))


def historical(case):
    # In the frame case only, both the frame and X projection of the
    # forearm are independent of shoulder. Only axial separation can
    # certify a cell after making the shoulder angle free.
    shoulder_axial_only = bool(case.active[0])
    if shoulder_axial_only:
        assert case.names == ["AxialRightBayFrame", "InstalledPiece044"]
        assert case.moves[1][-1][2:] == ((1.,0.,0.),(1.,0.,0.))
    domain = tuple(span if active and axis else (0.,0.) for axis,(span,active)
                   in enumerate(zip(((0.,0.),(0.,50.),(-35.,35.)),case.active,strict=True)))
    pending = deque([domain])
    leaves = []
    query_count = 0
    while pending:
        cell = pending.popleft()
        middle = tuple((lo+hi)/2 for lo,hi in cell)
        half = tuple((hi-lo)/2 for lo,hi in cell)
        a,b = axis_boxes(case,cell)
        clearance = (max(a[0][0]-b[1][0],b[0][0]-a[1][0]) if shoulder_axial_only
                     else axis_gap((a,b)))
        if clearance>GUARD:
            leaves.append([cell,"clear",clearance-GUARD,"interval swept axis bounds"])
            continue
        if max(half) <= .25 or query_count >= 64:
            leaves.append([cell,"open",None,"resolution or budget"])
            continue
        query_count += 1
        if not shoulder_axial_only:
            drift = case.drift(middle,half)
            if drift < 5.:
                measure,_,_ = case.at(middle,round(max(.065,drift+GUARD+.001),9))
                if "overlap_mm3" in measure:
                    leaves.append([cell,"contains_positive_point",0,measure])
                    continue
                floor = measure.get("distance_floor_mm",0)-drift-GUARD
                if floor>0:
                    leaves.append([cell,"clear",floor,"midpoint distance minus rigid drift"])
                    continue
        axis = max(range(3),key=lambda i:half[i])
        lo,hi = cell[axis]
        a,b = cell[:axis],cell[axis+1:]
        pending.extend((a+((lo,middle[axis]),)+b,a+((middle[axis],hi),)+b))
    sizes = Counter(row[1] for row in leaves)
    clear = sizes["clear"] == len(leaves)
    return {"pair_id":case.key,"domain_joint_deg":domain,
            "shoulder_axial_separation_all_angles":shoulder_axial_only,
            "method":"Historical pitch and fold geometry range. CAD limits remain unchanged.",
            "all_cells_guarded_clear":clear,"counts":dict(sizes),
            "minimum_clear_gap_floor_mm":min((row[2] for row in leaves if row[1]=="clear"),default=None),
            "cells":leaves}


if __name__ == "__main__":
    key = sys.argv[1]
    case = Case(key)
    result = historical(case)
    write(WORK/f"working-travel-{key.replace(':','-')}.json",{"archive_sha256":digest(MODEL),**result})
    print(key,result["counts"],flush=True)
