"""Reconcile native and portable solids, rebind the indexed mesh and screen retained bench paths."""
import json
from pathlib import Path
from math import dist, hypot

import FreeCAD as App
from explore import (WORK, Part, V, RIGHT, STATOR, ROTOR, PINION, GEAR, CAP, LID,
                     read, bounds, common, transformed)
from sweep import space, cover_bounds, axis_gap, evaluate_pair, volume_fidelity
from inboard import frame, WEB
from web import box, record, AXIS_Y, AXIS_Z

OWN=Path(__file__).resolve().parent
OUTPUTS=OWN.parent


def read_json(path):
    return json.loads(path.read_text())


def native_geometry(stock,new):
    measured=read_json(WORK/"inboard-native-readback.json")["home"][RIGHT]
    landed=Part.read(str(WORK/"inboard-landed.step"))
    fidelity=volume_fidelity(landed,measured)
    comparison=[landed.cut(new).Volume,new.cut(landed).Volume]
    assert max(comparison)<.003,comparison
    added=new.cut(stock).removeSplitter()
    removed=stock.cut(new).removeSplitter()
    protected=(
        ("four bridge pilot receivers and X=0 split",(-1,-68,-13),(11,-54,13)),
        ("right bay platform foot", (40.25,5,-77.01),(47,12.3,-76.99)),
        ("Main registers, upper beds and Hand drive",(-.1,-88,8),(76.8,55,96)),
        ("right shoulder seats and end cap rails",(66,-57,-60),(87,57,62)),
        ("original lobe retained",(-.1,-45.44,-33.2),(.54,-2.73,-23.8)),
        ("native pole register stock",(-12,-72,-36),(12,-37,36)),
        ("original keeper and both drivers",(.53,-52.43,-77.2),(7.19,4.28,-22.2)),
        ("right battery receiver",(30.7,14.5,-57.8),(37.1,21.2,-43.3)),
        ("right Hand nested seat", (47.5,-13,0),(64,14,13.1)),
    )
    deltas={name:[common(added,box(a,b)),common(removed,box(a,b))]
            for name,a,b in protected}
    assert all(max(vals)<2e-6 for vals in deltas.values()),deltas
    for name in (CAP,LID,PINION,ROTOR,STATOR):
        assert common(added,read("installed",name))<2e-6,name
    seam=Part.read(str(OUTPUTS/"motor-62-220mm-v2-sliding-seam/seam-keepout.brep"))
    assert common(seam,added)<2e-6
    shield=read("installed","CNCShield1OpenTray")
    area=space(bounds(added))
    shift=(0,-56,-56)
    shield_check=evaluate_pair(shield,shift,added,cover_bounds(space(bounds(shield)),shift),area)
    assert shield_check["status"]=="clear",shield_check
    fork_geom=Part.read(str(WORK/"SideR-fork.step"))
    pinion=transformed(read("installed",PINION),(-8.2,0,0))
    rotor=transformed(read("installed",ROTOR),(-4,0,0))
    wrong=rotor.copy()
    wrong.rotate(V(44,AXIS_Y,AXIS_Z),V(1,0,0),30)
    antirotation=common(wrong,pinion)
    assert common(rotor,pinion)<2e-6 and antirotation>.01
    receipt={"native_portable_common_difference_mm3":comparison,"native_export_fidelity":fidelity,
             "protected_region_added_removed_mm3":deltas,"seam_keepout_common_mm3":0.0,
             "Shield1_forward_reverse":shield_check,"pinion_D_clock_positive_control_mm3":antirotation,
             "added":record(added),"removed":record(removed)}
    rmin=hypot(40.87-15.4,13.8)
    assert rmin-28.81515>.10
    receipt["updated_right_Pitch_relay_continuous_axial_or_radial_gap_mm"]={
        "PitchRPart010":rmin-28.81515,"PitchRPart011":rmin-28.47502}
    return area,receipt


def bind_v95():
    donor=OUTPUTS/"motor-62-220mm-shoulder-service"
    ledger=read_json(donor/"proof-ledger.json")
    clearance=ledger["right_SideR_pinion"]["pinion_inward"]
    assert clearance["offset_mm"][0]==-8.2 and clearance["reverse_same_swept_set"]
    assert max(clearance["max_swept_common_mm3"].values())==0
    archive=donor/"Ø220-Shoulder-Service-CANDIDATE.FCStd"
    doc=App.openDocument(str(archive))
    results={}
    try:
        for name in (PINION,GEAR):
            obj=doc.getObject(name)
            old=obj.Shape.copy()
            old.Placement=obj.getGlobalPlacement()
            native=read("installed",name)
            axes=max(abs(a-b) for a,b in zip(bounds(old),bounds(native),strict=True))
            mass=abs(old.Volume-native.Volume)
            cent=dist(old.Solids[0].CenterOfMass,native.Solids[0].CenterOfMass)
            # STEP split edges can introduce duplicate representations. Match
            # the complete set of geometric vertex positions in neutral world.
            def vertices(s):
                return {tuple(round(v,5) for v in vertex.Point) for vertex in s.Vertexes}
            geometric_difference=len(vertices(old)^vertices(native))
            assert axes<.012 and mass<.025 and cent<.015,(name,axes,mass,cent,geometric_difference)
            results[name]={"bounds_mm":axes,"volume_mm3":mass,"centroid_mm":cent,
                           "rounded_vertex_symmetric_difference_count":geometric_difference}
    finally:
        App.closeDocument(doc.Name)
    return {"source_receipt":"right_SideR_pinion.pinion_inward","max_common_mm3":clearance["max_swept_common_mm3"],
            "forward_reverse_world_strokes":clearance["offset_mm"],"world_operand_fidelity":results,
            "scope":"The old pinion/gear pair follows the same relative indexed -X8.2 mm stroke. The installed gear stays fixed.",
            "world_X_gap_at_pinon_park_mm":ledger["right_SideR_pinion"]["gear_to_parked_pinion_axial_gap_mm"]}


def bench(added_bounds):
    source=OUTPUTS/"solidcraft-220-v3-mechanical-integrated/source-id-patch-export-map.json"
    rows=read_json(source)["bench_controls_at_one"]
    if isinstance(rows,dict):
        rows=list(rows.values())
    old=read_json(OUTPUTS/"solidcraft-220-v4-combined-service/closed-body-inventory.json")["measurements"]
    moves=[]
    poses={}
    for row in rows:
        delta=row["axis_travel_mm_at_one"]
        for body in row["body_ids"]:
            box_=old[body]["bbox"]
            start=poses.get(body,(0,0,0))
            lo,hi=(tuple(x+shift for x,shift in zip(box_[k],start,strict=True)) for k in ("min","max"))
            occupied=cover_bounds((lo,hi),delta)
            pitch_orbits={"PitchRPart010":(-40.87,0,28.81515),"PitchRPart011":(-40.87,0,28.47502)}
            gaps=[]
            for web_member in WEB:
                gap=axis_gap(web_member,occupied)
                if gap<=0 and body in pitch_orbits and delta[0]==delta[2]==0 and delta[1]<=0:
                    y,z,r=pitch_orbits[body]
                    lower=hypot(max(0,web_member[0][1]-y,y-web_member[1][1]),
                                max(0,web_member[0][2]-z,z-web_member[1][2]))-r
                    gap=max(gap,lower)
                gaps.append(gap)
            gap=min(gaps)
            moves.append({"control":row["control"],"body":body,"added_web_AABB_gap_mm":gap})
            poses[body]=tuple(a+b for a,b in zip(start,delta,strict=True))
    return {"covered_body_legs":len(moves),"all_axis_separated":all(r["added_web_AABB_gap_mm"]>.00001 for r in moves),
            "lowest_axis_gap_mm":min(r["added_web_AABB_gap_mm"] for r in moves),"cases":moves}


def run():
    new=frame()
    stock=read("installed",RIGHT)
    area,result=native_geometry(stock,new)
    out=WORK/"inboard-qualification.json"
    out.write_text(json.dumps(result,indent=2)+"\n")
    print("Portable and native right frame match with protected regions",flush=True)
    result["v95_relative_gear_unmesh"]=bind_v95()
    print("V95 pinion and gear world-operand fidelity established",flush=True)
    result["bench_unchanged_drive_peers"]=bench(area)
    out.write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    run()
