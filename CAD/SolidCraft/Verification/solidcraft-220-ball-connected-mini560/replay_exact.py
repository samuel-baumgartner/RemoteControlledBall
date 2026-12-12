"""Check native STEP transfers against exact R8 solids and actual H ramp starts."""
from math import degrees, dist, pi
from pathlib import Path
import sys

from build import BENCH, RECEIVER, ROW_NAMES
from context import BASE, FIXED, RECIPES, SHELL, SOURCE, TRAY, WORK, digest, read, write
from handoff_exact import equivalence
from exact_left import Part, V, bounds, box, moved, volume
from exact_mini import path_check
from lane_family import endpoints
from park_support import ARCHIVED
from pose import pose
from wire import PAD, route_solid

DIST = 5e-7

def supported_shape(path, expected):
    shape=Part.read(str(path))
    assert shape.isValid() and shape.isClosed() and len(shape.Solids)==1, path
    assert abs(volume(shape)-expected["volume_mm3"])<max(.001,volume(shape)*2e-7),path
    delta=max(abs(u-v) for a,b in zip(bounds(shape),(expected["bbox"]["min"],expected["bbox"]["max"]),strict=True)
              for u,v in zip(a,b,strict=True))
    assert delta < .003, (path,delta)
    return shape

def exact_route(actual, recipe, jacket_radius=PAD):
    """Identify the exact trimmed cylinder and torus surfaces and both caps."""
    faces=list(actual.Faces)
    parts=[]
    for piece in recipe:
        if jacket_radius==PAD:
            parts.append(route_solid(piece))
        elif piece[0]=="line":
            start,end,axis,_=endpoints(piece)
            parts.append(Part.makeCylinder(jacket_radius,dist(start,end),V(*start),V(*axis)))
        else:
            _,center,radial,tangent,angle,_=piece
            start,_,start_axis,_=endpoints(piece)
            edge=Part.makeCircle(jacket_radius,V(*start),V(*start_axis))
            parts.append(Part.Face(Part.Wire([edge])).revolve(
                V(*center),V(*radial).cross(V(*tangent)),degrees(angle)))
    assert len(faces)==len(parts)+2
    actual_volume=volume(actual)
    reference_volume=sum(map(volume,parts))
    assert abs(actual_volume-reference_volume)<1e-6
    residuals=[]
    length=0.
    for segment, part in zip(recipe,parts,strict=True):
        kind = Part.Cylinder if segment[0]=="line" else Part.Toroid
        [reference] = [face for face in part.Faces if isinstance(face.Surface,kind)]
        surf = reference.Surface
        def matches(face):
            actual = face.Surface
            if not isinstance(actual,kind):
                return False
            if min((actual.Axis-surf.Axis).Length,(actual.Axis+surf.Axis).Length)>DIST:
                return False
            if abs(reference.Area-face.Area)>DIST:
                return False
            if isinstance(surf,Part.Toroid):
                if max(abs(actual.MajorRadius-8),abs(actual.MinorRadius-jacket_radius),
                       (actual.Center-surf.Center).Length)>DIST:
                    return False
                u, v, a, b = face.ParameterRange
                if abs(v-u-segment[4])>DIST or abs(b-a-2*pi)>DIST:
                    return False
            else:
                if abs(actual.Radius-jacket_radius)>DIST or (actual.Center-surf.Center).cross(surf.Axis).Length>DIST:
                    return False
                u, v, a, b = face.ParameterRange
                if abs(v-u-2*pi)>DIST or abs(b-a-segment[3])>DIST:
                    return False
            return max(abs(x-y) for ab,cd in zip(bounds(reference),bounds(face),strict=True)
                       for x,y in zip(ab,cd,strict=True))<DIST
        matches_=[f for f in faces if matches(f)]
        assert len(matches_)==1,(segment,[(type(f.Surface).__name__,f.Area,bounds(f)) for f in faces])
        match=matches_[0]
        faces.remove(match)
        residuals.append(abs(match.Area-reference.Area))
        u,v,a,b=match.ParameterRange
        length += (v-u)*match.Surface.MajorRadius if segment[0]=="arc" else b-a
    assert len(faces)==2
    caps=[]
    for end,face in zip((endpoints(recipe[0])[0::2],endpoints(recipe[-1])[1::2]),
                        sorted(faces,key=lambda x:dist(tuple(x.CenterOfMass),recipe[0][1])),strict=True):
        point,tangent=end
        assert isinstance(face.Surface,Part.Plane)
        assert dist(tuple(face.CenterOfMass),point)<DIST
        assert min((face.Surface.Axis-V(*tangent)).Length,(face.Surface.Axis+V(*tangent)).Length)<DIST
        assert abs(face.Area-pi*jacket_radius*jacket_radius)<DIST
        caps.append({"center_mm":list(face.CenterOfMass),"analytic_tangent":list(tangent)})
    return {"trimmed_analytic_faces":len(recipe),"maximum_face_area_residual_mm2":max(residuals),
            "volume_residual_mm3":abs(actual_volume-reference_volume),"centerline_length_mm":length,
            "jacket_diameter_mm":2*jacket_radius,"bend_radius_mm":8.,"caps":caps}


def receiver_operands(native):
    """Use individually bounded pieces of the exact seated receiver union."""
    proof=read(BASE/"receipts/Mini560-park-support.json")
    head_hash=digest(ARCHIVED)
    assert proof["archives"]["receiver_geometry"]==head_hash
    head=Part.read(str(ARCHIVED))
    z=bounds(head)[0][2]
    neck=box((19.25,76.5,z),(22.,79.5,z+1.3))
    beam=box((21.8,76.5,z-3.),(86.,79.5,z+1.3))
    union=equivalence(native,head.fuse(neck).fuse(beam).removeSplitter())
    return {"head":head,"neck":neck,"beam":beam}, {"head_sha256":head_hash,**union}

def inherited():
    continuous=read(BASE/"receipts/Mini560-continuous.json")
    station_receipt=read(BASE/"receipts/Mini560-lanes-exact.json")
    stations=station_receipt["station_results"]
    receiver=read(BASE/"receipts/Mini560-park-support.json")
    assert continuous["archive_sha256"]==receiver["archive_sha256"]==station_receipt["archive_sha256"]==digest(SOURCE)
    assert len(stations)==9 and continuous["full_motion_certified"] and continuous["same_curve_forward_and_return"]
    assert all(not s["positive_common"] and not s["untransferred_near"] and
               not s["between_variable_lanes"]["positive_common"] for s in stations)
    intervals=[c for row in continuous["coverage"] for c in row["intervals"]]
    assert len(intervals)==464 and all(c["lower_mm"]>0 for c in intervals)
    for row in continuous["coverage"]:
        cells=row["intervals"]
        assert row["unexamined_cells"]==0 and cells[0]["fraction"][0]==0 and cells[-1]["fraction"][1]==1
        assert all(p["fraction"][1]==q["fraction"][0] for p,q in zip(cells,cells[1:]))
    assert receiver["nominal_receiver_geometry_certified"] and len(receiver["tool_sweeps"])==32
    return {"baseline_archive_sha256":digest(SOURCE),"interval_count":len(intervals),
            "minimum_interval_lower_mm":min(c["lower_mm"] for c in intervals),
            "guard_mm":continuous["guard_mm"],"exact_station_count":len(stations),
            "interval_receipt_sha256":digest(BASE/"receipts/Mini560-continuous.json"),
            "park_receipt_sha256":digest(BASE/"receipts/Mini560-park-support.json")}

def signed_shells():
    rows={}
    for name in SHELL:
        neutral=Part.read(str(WORK/"roll-neutral"/f"{name}.step"))
        assert neutral.isValid() and neutral.isClosed()
        for angle in (-15,15):
            actual=Part.read(str(WORK/f"roll-{angle:+d}"/f"{name}.step"))
            expected=neutral.copy()
            expected.rotate(V(0,0,0),V(1,0,0),angle)
            vertices=[Part.Vertex(v.Point) for v in expected.Vertexes]
            chosen=[]
            for point in vertices:
                wrong=point.distToShape(neutral)[0]
                if wrong>1e-3:
                    error=point.distToShape(actual)[0]
                    assert error<5e-6,(name,angle,wrong,error)
                    chosen.append({"point_mm":tuple(point.Point),"correct_distance_mm":error,
                                   "neutral_distance_mm":wrong})
                    if len(chosen)==3:
                        break
            assert len(chosen)>=3,(name,angle)
            rows[f"{name} {angle:+d} deg"]=chosen
    return rows

def main(candidate):
    source=read(WORK/"native-replay.json")
    assert source["archive_sha256"]==digest(candidate)
    native=source["checkpoints"]
    report={"archive_sha256":digest(candidate),"native_replay_sha256":digest(WORK/"native-replay.json"),
            "reused_route_proof":inherited(),"checkpoint_fidelity":{},
            "analytic_leg_midpoints":[pose(i,.375) for i in range(1,9)]}
    parked={}
    recipes=read(RECIPES)
    handoff=read(WORK/"handoff-exact.json")
    for i,row in enumerate(ROW_NAMES[1:],1):
        measured = native[row]["padded_flex"]
        sides={}
        for side, name in zip("AB",native[row]["live_flex"],strict=True):
            ref=recipes[i]["lanes"][side]["recipe"]
            part=supported_shape(WORK/"stations"/f"{i:02}"/f"{name}.step",measured[name])
            nominal=supported_shape(WORK/"stations-nominal"/f"{i:02}"/f"{name}.step",
                                    native[row]["readback"][name])
            entry=handoff["lanes"][side]
            guarded=exact_route(part,ref)
            installed=exact_route(nominal,ref,1.6)
            flex=pose(i,1.)["lanes"][side]["flex_mm"]
            for form in (guarded,installed):
                assert abs(form["centerline_length_mm"]-flex)<DIST, (row,side,form,flex)
                assert dist(form["caps"][0]["center_mm"],entry["section_03_start_mm"])<DIST
                seam=[a+b for a,b in zip(entry["jacket_01_seam_mm"],recipes[i]["translation_mm"],strict=True)]
                assert dist(form["caps"][1]["center_mm"],seam)<DIST
            sides[side]={"guarded":guarded,"installed":installed,"cut_mm":entry["cut_mm"],
                         "formed_pad_terminal_mm":[a+b for a,b in
                            zip(entry["actual_native_terminal_caps_mm"]["pad exit 03 end"],
                                recipes[i]["translation_mm"],strict=True)]}
        report["checkpoint_fidelity"][row]=sides
        print("Exact native R8 face and cap fidelity",row,flush=True)
        write(WORK/"exact-replay.json",report)

    folder=WORK/"tool-operands"
    park=recipes[-1]["translation_mm"]
    expected_park=source["full_park_readback"]
    prepped = native[ROW_NAMES[0]]["readback"]
    for name in TRAY:
        shape=supported_shape(folder/f"{name}.step",prepped[name])
        parked[name]=moved(shape,park)
    for n in FIXED:
        parked[n]=supported_shape(WORK/"handoff"/f"{n}.step",read(WORK/"handoff-native.json")["padded_prepared"][n])
    for name,file in ((RECEIVER,"Mini560-outboard-park-receiver.brep"),(BENCH,"Mini560-outboard-bench-channel.brep")):
        shape=supported_shape(folder/f"{name}.step",expected_park[name])
        proof=Part.read(str(BASE/"geometry"/file))
        report.setdefault("receiver_fidelity",{})[name]=equivalence(shape,proof)
        parked[name]=shape
    for side in "AB":
        path=BASE/"geometry"/f"Mini560-lanes-08-{side}.brep"
        for j,piece in enumerate(Part.read(str(path)).Solids):
            parked[f"{side} guarded section {j+1}"]=piece
    r=parked[RECEIVER]
    tray=parked["StepdownOpenTray"]
    b=parked[BENCH]
    report["receiver_reactions"]={
        "tray_seat_gap_mm":r.distToShape(tray)[0], "tray_seat_common_mm3":volume(r.common(tray)),
        "tray_up_0p03_mm3":volume(moved(r,(0,0,.03)).common(tray)),
        "tray_X0p30_mm3":volume(r.common(moved(tray,(.30,0,0)))),
        "bench_seat_gap_mm":r.distToShape(b)[0],"bench_seat_common_mm3":volume(r.common(b)),
        "bench_down_0p03_mm3":volume(moved(r,(0,0,-.03)).common(b)),
        "bench_y_0p13_mm3":volume(moved(r,(0,.13,0)).common(b)),
        "receiver_approach_shell_axis_gap_mm":prepped["InstalledPiece292"]["bbox"]["min"][0]-120}
    reactions=report["receiver_reactions"]
    assert 0.9999<reactions["receiver_approach_shell_axis_gap_mm"]
    assert all(v<1e-6 for k,v in reactions.items() if "seat" in k)
    assert all(v>1e-3 for k,v in reactions.items() if "_mm3" in k and "seat" not in k)

    # On every native ramp verify the actual moving origin and travel
    # against the changed tray, 3.7 mm conductors and exact seated fixture.
    receiver_parts, report["receiver_sweep_union_fidelity"]=receiver_operands(r)
    sweep_peers={n:shape for n,shape in parked.items() if n!=RECEIVER}
    sweep_peers.update({f"{RECEIVER} {n}":shape for n,shape in receiver_parts.items()})
    tests=[]
    report["H_changed_peer_ramps"]=tests
    for i,step in enumerate(source["H_transactions"],1):
        for name,direction in step["actual_delta_mm"].items():
            shape=supported_shape(folder/f"H{i:02}"/f"{name}.step",step["from"][name])
            outcomes={peer:path_check(shape,solid,direction) for peer,solid in sweep_peers.items()}
            hits={p:r for p,r in outcomes.items() if r["status"]!="clear"}
            row={"transaction":step["label"],"body":name,"actual_travel_mm":direction,
                 "checked_peers":len(outcomes),"stops":hits,
                 "receiver_clearance_bounds_mm":{peer:r["lower_mm"] for peer,r in outcomes.items()
                     if peer.startswith(RECEIVER) and r["status"]=="clear"},
                 "minimum_lower_mm":min(v["lower_mm"] for v in outcomes.values() if v["status"]=="clear")}
            tests.append(row)
            if hits:
                for peer,hit in hits.items():
                    if hit["status"]=="blocked":
                        collision=moved(shape,tuple(hit["fraction"]*v for v in direction)).common(sweep_peers[peer])
                        witness=f"H{i:02}-{len(tests):02}-{peer.replace(' ','-')}.brep"
                        collision.exportBrep(str(WORK/witness))
                        hit["witness"]=witness
            print("Exact H ramp",len(tests),step["label"],name,hits,flush=True)
            write(WORK/"exact-replay.json",report)
    assert len(tests)==32
    # Positive control: intentionally seat the fork early, with tray neutral.
    fork=source["H_transactions"][1]["from"]["WSServiceFork"]
    native_fork=supported_shape(folder/"H02/WSServiceFork.step",fork)
    initial_tray=supported_shape(folder/"StepdownOpenTray.step",prepped["StepdownOpenTray"])
    wrong=moved(native_fork,(0,0,-5)).common(initial_tray)
    assert volume(wrong)>300
    report["premature_fork_tray_common_mm3"]=volume(wrong)

    origin=supported_shape(folder/"StepdownStock.step",prepped["StepdownStock"])
    keeper=supported_shape(folder/"StepdownKeeper.step",prepped["StepdownKeeper"])
    registered=volume(origin.common(initial_tray))+volume(origin.common(keeper))
    assert registered<2e-6
    holds={}
    for idx,axis in enumerate("XYZ"):
        for sign in (-1,1):
            displacement=tuple(sign*.35 if i==idx else 0 for i in range(3))
            shifted=moved(origin,displacement)
            positive=volume(shifted.common(initial_tray))+volume(shifted.common(keeper))
            assert positive>1e-4,(axis,sign,positive)
            holds[f"{sign:+d}{axis}"]=positive
    report["installed_keykeeper"]={"seated_common_mm3":registered,"0p35_mm_capture_probes_mm3":holds}
    report["signed_shell_witnesses"]=signed_shells()
    report["H_verified_against_changed_peers"]=not any(x["stops"] for x in tests)
    write(WORK/"exact-replay.json",report)
    assert report["H_verified_against_changed_peers"]

if __name__ == "__main__":
    main(Path(sys.argv[1]))
