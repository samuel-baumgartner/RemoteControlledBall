"""Re-evaluate the 13 sealed installed witnesses against pose-bound current operands."""
from math import dist, pi
from pathlib import Path
import sys

from hand_exit import OWN, WORK, Part, V, FRAME, LeftShapes, bounds, box, check, digest, moved, read, volume, witness, write
from build import ANCHOR, CARRIER, RADIUS
from transfer import WITNESSES, bindings, canonical, doc, recipe_with_occurrence

TOL = 2e-7


def step_source(folder, name, expected):
    path=WORK/"witness-transfer"/f"{folder}-{name}.step"
    shape=Part.read(str(path))
    assert shape.isValid() and shape.isClosed() and len(shape.Solids)==1, name
    assert abs(volume(shape)-expected["volume_mm3"]) < max(.02,volume(shape)*.0006),name
    assert dist(tuple(shape.Solids[0].CenterOfMass),expected["center_of_mass"]) < .004,name
    assert max(abs(a-b) for k,r in zip(("min","max"),bounds(shape),strict=True)
               for a,b in zip(r,expected["bbox"][k],strict=True))<.004,name
    return shape


def cylinders(screw):
    rows=[]
    for face in screw.Faces:
        surface=face.Surface
        if surface.TypeId!="Part::GeomCylinder":
            continue
        axis=tuple(surface.Axis)
        i=max(range(3),key=lambda j:abs(axis[j]))
        assert abs(abs(axis[i])-1)<1e-8,axis
        projected=tuple(bound[i] for bound in bounds(face))
        rows.append((surface.Radius,tuple(surface.Center),i,projected))
    assert len(rows)==2,rows
    return sorted(rows)


def zone(shape, axis, start, end):
    lo,hi=map(list,bounds(shape))
    lo=[x-.1 for x in lo]
    hi=[x+.1 for x in hi]
    lo[axis],hi[axis]=sorted((start,end))
    solid=shape.common(box(lo,hi))
    assert solid.isNull() or solid.isValid()
    return solid


def disk(center, axis, station, radius):
    pos=list(center)
    pos[axis]=station
    normal=V(*(1 if i==axis else 0 for i in range(3)))
    return Part.Face(Part.Wire([Part.makeCircle(radius,V(*pos),normal)]))


def screw_interface(screw, peer, common):
    (r,center,axis,(a,b)),(R,head,axis2,(c,d))=cylinders(screw)
    assert axis==axis2 and all(abs(center[j]-head[j])<1e-8 for j in range(3) if j!=axis)
    under=a if abs(a-d)<1e-7 else b
    tip=b if under==a else a
    assert min(abs(under-c),abs(under-d))<1e-7
    def metric(sh):
        return 0. if not sh.Solids else volume(sh)
    head_common=metric(zone(common,axis,c,d)) if common.Solids else 0.
    shaft_common=metric(zone(common,axis,a,b)) if common.Solids else 0.
    assert abs(head_common+shaft_common-volume(common))<2e-6
    # Record the axial occupancy as geometry. Cylinders have no separate
    # nominal threaded band, so these regions cannot be assigned thread fit.
    stations=[]
    levels=[under+(tip-under)*f for f in (.05,.25,.50,.75,.95)]
    if common.Solids:
        lo,hi=(v[axis] for v in bounds(common))
        clipped=(max(a,lo),min(b,hi))
        if clipped[0]+.001<clipped[1]:
            levels.extend(clipped[0]+(clipped[1]-clipped[0])*f for f in (.1,.5,.9))
    for t in sorted(set(levels)):
        radii=(.1*r,.6*r,.9*r,r,1.1*r)
        measures=[]
        for rr in radii:
            gauge=disk(center,axis,t,rr)
            common_disk=gauge.common(peer)
            assert common_disk.isNull() or common_disk.isValid()
            measures.append({"radius_mm":rr,"peer_material_area_mm2":common_disk.Area,
                             "nominal_section_area_mm2":pi*rr*rr})
        stations.append({"axial_coordinate_mm":t,"radial_probes":measures})
    annulus=disk(head,axis,under,R).cut(disk(center,axis,under,r))
    annular_contact=annulus.common(peer)
    assert annular_contact.isNull() or annular_contact.isValid()
    axis_encroached=[r["axial_coordinate_mm"] for r in stations
                      if r["radial_probes"][0]["peer_material_area_mm2"]>1e-7]
    return {"axis":"XYZ"[axis],"underhead_coordinate_mm":under,"tip_coordinate_mm":tip,
            "modeled_shank_diameter_mm":2*r,"modeled_head_diameter_mm":2*R,
            "head_common_mm3":head_common,"shaft_envelope_common_mm3":shaft_common,
            "thread_zone":{"status":"unresolved", "evidence":"One shaft cylinder bounds the entire modeled shaft. No thread start, flank, root or runout separates plain shank from threaded occupancy."},
            "plain_shank_status":"axial occupancy measured, thread limit unresolved",
            "bearing_seat":{"annulus_area_mm2":annulus.Area,"peer_common_at_nominal_seat_mm2":annular_contact.Area,
                            "positive_head_common_is_interference":head_common>TOL},
            "nominal_bore_sections":stations,"near_axis_material_axial_coordinates_mm":axis_encroached,
            "bore_classification":("peer material enters the small coaxial section at sampled coordinates"
                                   if axis_encroached else
                                   "sampled core sections clear; shaft annulus and thread fit remain unresolved")}


def measure(source, candidate, output, geometry):
    transfer=read(WORK/"witness-transfer.json")
    assert transfer["model_sha256"]==digest(source)
    archived=read(WITNESSES)
    assert digest(WITNESSES)==transfer["source_witness_sha256"]
    candidate_doc=doc(candidate)
    candidate_bodies=bindings(candidate_doc)
    current={}
    for name,source_id in transfer["identity"].items():
        f=candidate_bodies[name]
        assert (f["id"],f["component"])==(source_id["feature_id"],source_id["component_id"]),name
        h=canonical(recipe_with_occurrence(candidate_doc,name))
        assert (h!=source_id["current_placed_recipe_sha256"]) == (name==ANCHOR), name
        current[name]={"placed_recipe_sha256":h,"feature_id":f["id"],"component_id":f["component"]}
    frame=LeftShapes(source)[FRAME]
    new_screw=Part.read(str(WORK/"inboard-anchor-completed.step"))
    assert new_screw.isValid() and new_screw.isClosed() and len(new_screw.Solids)==1
    records=[]
    for witness_index,w in enumerate(archived["witnesses"],1):
        angle=w["controls_deg"].get("WS",0.)
        key=f"{angle:g}"
        posed=transfer["posed"][key]["native_metrics"]
        names=w["pair"]
        shapes=[frame if n==FRAME else step_source(key,n,posed[n]) for n in names]
        if FRAME in names:
            assert abs(volume(frame)-posed[FRAME]["volume_mm3"]) < .25
            assert dist(tuple(frame.Solids[0].CenterOfMass),posed[FRAME]["center_of_mass"]) < .004
        a,b=shapes
        window=box(w["local_inspection_window_mm"]["min"], w["local_inspection_window_mm"]["max"])
        if FRAME in names:
            frame_box=bounds(shapes[1-names.index(FRAME)])
            clip=box([v-.3 for v in frame_box[0]], [v+.3 for v in frame_box[1]])
            shapes[names.index(FRAME)]=frame.common(clip)
            a,b=shapes
        common=a.common(b)
        assert common.isNull() or common.isValid(),names
        amount=volume(common)
        measured={"overlap_mm3":amount,"pose_native_metrics":{n:posed[n] for n in names},
                 "common_outside_original_local_window_mm3":volume(common.cut(window)) if common.Solids else 0.}
        if amount>TOL:
            filename=f"Installed-{witness_index:02d}-common.brep"
            common.exportBrep(str(geometry/filename))
            measured.update(witness=witness(common),geometry=filename)
        row={"archived":w,"source_operand_identities":{n:transfer["identity"][n] for n in names},
             "source_named_pose_exact_return":transfer["posed"][key]["restored_exact"],
             "candidate_identities":{n:current[n] for n in names},
             "dual_path_pose":measured,"candidate_status":"positive nominal intersection unresolved"}
        if any(n.startswith("SwitchPlunger") for n in names):
            assert amount<TOL and a.distToShape(b)[0]>0.,names
            row.update(candidate_status="clear at named witness under inherited signed stroke law",
                       candidate_exact_gap_mm=a.distToShape(b)[0])
        else:
            idx=next(i for i,n in enumerate(names) if "Screw" in n)
            row["fastener_interface"]=screw_interface(shapes[idx],shapes[1-idx],common)
            changed = new_screw if names[idx]==ANCHOR else shapes[idx]
            result=changed.common(shapes[1-idx])
            assert result.isNull() or result.isValid()
            row["candidate_overlap_mm3"]=volume(result)
            if names[idx]==ANCHOR and names[1-idx]==CARRIER:
                assert amount>.016 and volume(result)<TOL
                old=shapes[idx]
                shaft,head=cylinders(old)
                _, _, axis, (p,q)=shaft
                goal=zone(old,axis,p,q)
                proof={"old_shaft_area_and_volume_retained": volume(goal.cut(new_screw))<TOL,
                       "subset_error_mm3":volume(new_screw.cut(old)),
                       "old_volume_mm3":volume(old),"new_volume_mm3":volume(new_screw),
                       "new_head_radius_mm":RADIUS,
                       "old_underhead_plane_mm":head[-1][0],
                       "new_underhead_plane_mm":cylinders(new_screw)[-1][-1][0],
                       "bearing_annulus_area_old_mm2":pi*(head[0]**2-shaft[0]**2),
                       "bearing_annulus_area_new_mm2":pi*(RADIUS**2-shaft[0]**2),
                       "carrier_gap_mm":new_screw.distToShape(shapes[1-idx])[0],
                       "head_to_carrier_gap_mm":zone(new_screw,axis,*head[-1]).distToShape(shapes[1-idx])[0]}
                assert proof["old_shaft_area_and_volume_retained"]
                assert proof["subset_error_mm3"]<TOL and proof["carrier_gap_mm"]>.009, proof
                assert abs(proof["new_underhead_plane_mm"]-proof["old_underhead_plane_mm"])<1e-8
                row.update(candidate_status="fixed carrier and inboard screw clear in all three saved rows",anchor_clearance=proof)
            elif volume(result)<=TOL:
                row["candidate_status"]="no positive common resolved in checked pose; fit remains open"
        records.append(row)
        print("Installed",witness_index,names,round(amount,7),row["candidate_status"],flush=True)
    write(output,{"source_sha256":digest(source),"candidate_sha256":digest(candidate),
          "archived_witness_file_sha256":digest(WITNESSES),"witnesses":records,
          "invariant_and_moving_census_acceptance_changed":False})


if __name__=="__main__":
    measure(*(Path(s) for s in sys.argv[1:]))
