"""Exact obstruction strips for independent HandL journal and local seat withdrawal."""
from math import dist
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
sys.path[:0] = [str(OWN.parent/"solidcraft-220-ball-service-closure"),
                str(OWN.parent/"solidcraft-220-ball-dual-path")]
from hand import BELT, CARRIER, FRAME, JOURNALS, LeftShapes, Part, V, bounds, box, check, moved, volume, witness
from exact_mini import bound_gap, swept_bounds
from integrate import WORK, digest, read, write

STROKE = 16.
GUARD = .020
ORIGIN = (0.,0.,0.)


def require_solid(shape, name):
    assert shape.isValid() and len(shape.Solids)==1 and shape.isClosed(), name


def read_step(folder, name, measured):
    shape = Part.read(str(folder/f"{name}.step"))
    require_solid(shape, name)
    lo,hi = bounds(shape)
    assert max(abs(x-y) for a,b in zip((lo,hi), (measured["bbox"]["min"],measured["bbox"]["max"]),strict=True)
               for x,y in zip(a,b,strict=True)) < .004, name
    assert dist(tuple(shape.Solids[0].CenterOfMass),measured["center_of_mass"]) < .004, name
    assert abs(volume(shape)-measured["volume_mm3"]) < max(.02,volume(shape)*.0006), name
    return shape


def travel_map(body, peers, span, dest, label):
    """Cover the entire leg by guarded clear intervals or stop-containing/unresolved intervals."""
    report = {}
    limits = swept_bounds(body, span)
    axis = max(range(3),key=lambda i:abs(span[i]))
    length = abs(span[axis])
    for name, fixed in peers.items():
        extent = bounds(fixed)
        if bound_gap(limits,extent)>GUARD:
            report[name] = {"bounding_separation_mm":bound_gap(limits,extent)}
            continue
        # Only portions inside the whole travel box can influence the 0.020 mm guard.
        lower, upper = limits
        local = fixed.common(box([u-.1 for u in lower],[u+.1 for u in upper]))
        assert local.isNull() or local.isValid(), name
        if not local.Solids:
            report[name] = {"status":"clear", "lower_mm":.1, "method":"empty travel box with 0.1 mm margin"}
            continue
        ledger = []
        max_witness = None
        pending = [(0.,length)]
        cache = {}
        while pending:
            lo,hi = pending.pop()
            drift = (hi-lo)/2
            mid = (lo+hi)/2
            shift = tuple(v*mid/length for v in span)
            current = moved(body,shift)
            lower = bound_gap(bounds(current),bounds(local))
            if lower-drift>GUARD:
                ledger.append({"from_mm":lo,"to_mm":hi,"status":"clear","guarded_lower_mm":lower-drift-GUARD})
                continue
            distance = current.distToShape(local)[0]
            if distance-drift>GUARD:
                ledger.append({"from_mm":lo,"to_mm":hi,"status":"clear","guarded_lower_mm":distance-drift-GUARD})
                continue
            if distance<1e-7:
                common = current.common(local)
                assert common.isNull() or common.isValid(), (label,name,mid)
                overlap = volume(common)
                if overlap>2e-7:
                    if max_witness is None or overlap>max_witness[0]:
                        max_witness = overlap,mid,common
                    ledger.append({"from_mm":lo,"to_mm":hi,"status":"contains an exact obstruction",
                                    "at_mm":mid,"overlap_mm3":overlap})
                    continue
            if hi-lo<=.25:
                ledger.append({"from_mm":lo,"to_mm":hi,"status":"unresolved","at_mm":mid,"exact_distance_mm":distance})
                continue
            pending.extend(((mid,hi),(lo,mid)))
        assert ledger[0]["from_mm"]==0 and ledger[-1]["to_mm"]==length
        assert all(a["to_mm"]==b["from_mm"] for a,b in zip(ledger,ledger[1:])), (label,name)
        row={"same_pose_set_forward_and_inverse":True,"intervals":ledger}
        if max_witness:
            v,t,shape=max_witness
            file=f"HandL-{label}-{name}-stop.brep"
            shape.exportBrep(str(dest/file))
            row["largest_saved_witness"]={"at_mm":t,"shape":witness(shape),"file":file}
        report[name]=row
    return report


def geometry(source, folder, receipts):
    transfer=read(WORK/"hand-transfer.json")
    assert transfer["model_sha256"]==digest(source)
    measurements=transfer["metrics"]
    peers={n:read_step(WORK/"hand-transfer",n,r) for n,r in measurements.items() if n in (*JOURNALS,BELT,CARRIER)}
    frame=LeftShapes(source)[FRAME]
    fp=measurements[FRAME]
    assert abs(volume(frame)-fp["volume_mm3"]) < .25
    assert dist(tuple(frame.Solids[0].CenterOfMass),fp["center_of_mass"]) < .004
    assert max(abs(a-b) for k,r in zip(("min","max"),bounds(frame),strict=True)
               for a,b in zip(r,fp["bbox"][k],strict=True))<.004
    span_file=OWN.parent/"solidcraft-220-ball-dual-path/geometry/HandLGuardedSpan.brep"
    guarded=Part.read(str(span_file))
    remainder=frame.cut(guarded).removeSplitter()
    require_solid(remainder,"optimistic opened frame")
    # Grant prior support stages and free axial bearings so the frame, belt
    # and carrier can independently disprove this release ordering.
    base={"guarded_frame":remainder, BELT:peers[BELT],CARRIER:peers[CARRIER]}
    result={"model_sha256":digest(source),"transferred_native_metrics":transfer,
            "archived_guarded_span_sha256":digest(span_file),"fixed":list(base),
            "passed_support_and_tool_gates":False,
            "scope":"Optimistic release with the indexed belt held at its installed pose. The four guarded sheets are granted clear. Shaft, bronze halves, other removable peers and fixture approach are outside this obstruction-isolation test.",
            "clearance_guard_mm":GUARD,"travel":[]}
    for name in JOURNALS:
        journal=peers[name]
        for direction in (1,-1):
            label=f"{name}-{'inboard' if direction>0 else 'outboard'}"
            span=(direction*STROKE,0.,0.)
            fixed=base|{other:peers[other] for other in JOURNALS if other!=name}
            report=travel_map(journal,fixed,span,folder,label)
            result["travel"].append({"mover":name,"translation_mm":span,"peers":report})
            write(receipts/"HandL-axial-release.json",result)
            print(label, [(n, round(r.get("largest_saved_witness",{}).get("shape",{}).get("volume_mm3",0.),5))
                          for n,r in report.items()],flush=True)
    # Preserve the material at the outboard journal land as part of a local
    # shoe. The box only sections a candidate support. Its neighboring frame
    # and exact reaction probes remain available even if extraction fails.
    seat_box=box((-67.,-10.2,-10.2),(-59.58,10.2,10.2))
    seat=frame.common(seat_box).removeSplitter()
    land=frame.common(box((-63.10,-8.0,-8.0),(-59.61,8.0,8.0))).removeSplitter()
    assert seat.isValid() and land.isValid() and volume(land)>0.
    assert volume(land.cut(seat))<2e-7
    seat.exportBrep(str(folder/"HandL-local-outboard-seat-trial.brep"))
    result["local_seat"]={"bounds_mm":bounds(seat), "solid_count":len(seat.Solids),
                          "seat_material_mm3":volume(seat),"protected_land_mm3":volume(land),
                          "protected_land_missing_mm3":volume(land.cut(seat)),
                          "reaction_probes":[],"minimum_wall_and_key_qualification":"open"}
    for journal in JOURNALS:
        for axis in range(3):
            for sign in (-1,1):
                probe=tuple(sign*.03 if i==axis else 0. for i in range(3))
                shifted=moved(peers[journal],probe)
                old=volume(shifted.common(land))
                new=volume(shifted.common(seat))
                assert new+2e-7>=old
                result["local_seat"]["reaction_probes"].append(
                    {"journal":journal,"probe_translation_mm":probe,"original_protected_land_common_mm3":old,
                     "shoe_common_mm3":new})
    # The previous relocated sheets disturb the inboard lower-side bearing
    # region. Quantify a separate local lower shoe at that actual reaction
    # datum before introducing a printable joint or any frame relief.
    reaction_box=box((-55.1,-8.2,-3.15),(-50.6,-4.0,-.8))
    lower_shoe=frame.common(reaction_box).removeSplitter()
    require_solid(lower_shoe,"lower journal reaction shoe")
    lower_shoe.exportBrep(str(folder/"HandL-lower-reaction-shoe-trial.brep"))
    result["lower_reaction_shoe"]={"shape":witness(lower_shoe),
          "reaction_mm3":{},"qualification":"section of the genuine lower reaction land; keeper, key, full bearing wall and extraction open"}
    jacket=peers[JOURNALS[1]]
    for dy,dz in ((-.03,0.),(.03,0.),(0.,-.03),(0.,.03)):
        probe=moved(jacket,(0.,dy,dz))
        result["lower_reaction_shoe"]["reaction_mm3"][f"{dy:+.2f},{dz:+.2f}"]=volume(lower_shoe.common(probe))
    assert result["lower_reaction_shoe"]["reaction_mm3"]["-0.03,+0.00"]>1e-3
    # Test the new order with its axial seat traveling alongside the upper
    # half. Positive fixed-belt/carrier witnesses remain hard stops.
    assembly=Part.makeCompound([seat,peers[JOURNALS[0]]])
    rest=remainder.cut(seat).removeSplitter()
    result["local_seat"]["travel"]={}
    for direction in (1,-1):
        label="seat-"+("inboard" if direction>0 else "outboard")
        result["local_seat"]["travel"][label]=travel_map(assembly,base|{"guarded_frame":rest},
                                                         (direction*STROKE,0.,0.),folder,label)
        write(receipts/"HandL-axial-release.json",result)


if __name__=="__main__":
    geometry(*(Path(s) for s in sys.argv[1:]))
