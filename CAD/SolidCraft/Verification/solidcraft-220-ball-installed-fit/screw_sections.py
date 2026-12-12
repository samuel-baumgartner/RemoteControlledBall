"""Resolve screw-envelope occupancy into depth, seat, and radial observations."""

from current import BASE, FRAME, MODEL, WORK, digest, read, write
from geometry_check import Part,V,bounds,box,common,frame,shape,volume
from export_operands import SCREWS

AXIS=V(0,0,1)


def cylinder(x,y,r,z0,z1):
    return Part.makeCylinder(r,z1-z0,V(x,y,z0),AXIS)


def disk(x,y,r,z):
    return Part.Face(Part.Wire([Part.makeCircle(r,V(x,y,z),AXIS)]))


def annulus(x,y,lo,hi,z):
    return disk(x,y,hi,z).cut(disk(x,y,lo,z))


def axis_section(local,x,y,lo,hi):
    edge=Part.makeLine(V(x,y,lo),V(x,y,hi))
    return [[bounds(e)[0][2],bounds(e)[1][2]] for e in common(local,edge).Edges]


def screw_record(n):
    tag="interfaces"
    screw=shape(tag,n)
    structural=shape(tag,FRAME)
    axial=sorted((f.Surface.Radius,tuple(f.Surface.Center),bounds(f))
                 for f in screw.Faces if isinstance(f.Surface,Part.Cylinder))
    (r,(x,y,_),(low,high)),(R,_,_)=axial
    under,tip=low[2],high[2]
    local_box=box((x-R-1,y-R-1,under-.35),(x+R+1,y+R+1,tip+3.))
    local=common(structural,local_box)
    assert local.Solids
    core_r=.10
    recorded=common(screw,structural)
    raw_volume=volume(recorded)
    shaft=cylinder(x,y,r,under,tip)
    shaft_volume=volume(common(recorded,shaft))
    assert abs(raw_volume-shaft_volume)<2e-6, (n,under,tip,raw_volume,shaft_volume)
    axis_segments=axis_section(local,x,y,under-.25,tip+2.5)
    core=common(local,cylinder(x,y,core_r,under-.25,tip+2.5))
    core_intervals=[{"bounds_mm":bounds(s),"mm3":volume(s)} for s in core.Solids]
    landmarks={under,tip,under-.01,under+.01,tip-.01,tip+.01,tip+.25,tip+.75,tip+1.5}
    for u,v in axis_segments:
        for z in (u,v):
            if under-.25 < z < tip+2.5:
                landmarks.update((z-.01,z,z+.01))
        landmarks.add((u+v)/2)
    for solid in recorded.Solids:
        lo,hi=bounds(solid)
        landmarks.update((lo[2],hi[2],(lo[2]+hi[2])/2))
    stations=[]
    for z in sorted(landmarks):
        probes={str(round(rr,6)):common(local,disk(x,y,rr,z)).Area
                for rr in (core_r,.5,.8,1.,1.15,1.25,r,r+.1,R)}
        stations.append({"z_mm":z,"frame_area_mm2_by_probe_radius_mm":probes})
    receiver=[]
    gauge=annulus(x,y,r,R,under)
    for name in read(WORK/"interfaces.json")["names"]:
        if name in {n,"InstalledPiece291"}:
            continue
        peer=local if name==FRAME else shape(tag,name)
        section=common(peer,gauge)
        if section.Area>1e-7 or name in {FRAME,"InstalledV79V78BatterySaddle","InstalledV79V78LowerShieldTray"}:
            receiver.append({"peer":name,"bearing_area_at_underhead_mm2":section.Area,
                             "bearing_area_positive_side_mm2":common(peer,annulus(x,y,r,R,under+.01)).Area,
                             "bearing_area_negative_side_mm2":common(peer,annulus(x,y,r,R,under-.01)).Area})
    curved=[]
    for f in local.Faces:
        s=f.Surface
        if isinstance(s,Part.Cylinder) and abs(s.Axis.z)>.999999 and (
                abs(s.Center.x-x)<.04 and abs(s.Center.y-y)<.04):
            curved.append({"radius_mm":s.Radius,"bounds_mm":bounds(f),"area_mm2":f.Area})
    return {"screw":n,"axis_xy_mm":[x,y],"underhead_z_mm":under,"tip_z_mm":tip,
            "head_radius_mm":R,"shaft_radius_mm":r,"shaft_common_mm3":shaft_volume,
            "head_common_mm3":max(0.,raw_volume-shaft_volume),
            "axis_occupied_z_intervals_mm":axis_segments,"core_radius_mm":core_r,
            "core_occupied":core_intervals,"sections":stations,"underhead_seat":receiver,
            "nominal_bearing_annulus_mm2":gauge.Area,"local_coaxial_cylinder_faces":curved,
            "depth_classification":"approach-side axis occupancy precedes the clear installed tip"
            if any(a<b<tip for a,b in axis_segments) and not any(a<=tip<=b for a,b in axis_segments)
            else "axial fit unqualified"}


def inspect():
    result=read(BASE/"receipts/installed-witnesses.json")
    assert result["candidate_sha256"]==digest(MODEL)
    interfaces=[]
    for row in result["witnesses"]:
        f=row.get("fastener_interface")
        if not f or row.get("candidate_overlap_mm3",0) <= 2e-7:
            continue
        a,b=row["archived"]["pair"]
        assert f["head_common_mm3"] < 2e-7
        interfaces.append({"pair":[a,b],"operands":row["candidate_identities"],
               "shaft_envelope_mm3":f["shaft_envelope_common_mm3"],
               "head_common_mm3":f["head_common_mm3"],"near_axis_sample_z_or_axis_mm":
                   f["near_axis_material_axial_coordinates_mm"],
               "classification":"positive center occupancy, exact axial follow-up" if f["near_axis_material_axial_coordinates_mm"]
                   else "sampled radial shaft-envelope engagement candidate; thread and continuous core unqualified",
               "archived_exact_sections":f["nominal_bore_sections"],
               "archived_underhead_section":f["bearing_seat"]})
    assert len(interfaces)==10
    detailed=[screw_record(n) for n in SCREWS]
    for f in detailed:
        ref=next(row for row in interfaces if f["screw"] in row["pair"])
        assert abs(ref["shaft_envelope_mm3"]-f["shaft_common_mm3"])<2e-6
    write(WORK/"interfaces-exact.json",{
        "archive_sha256":digest(MODEL),"baseline_receipt_sha256":digest(BASE/"receipts/installed-witnesses.json"),
        "envelope_classifications":interfaces,"center_stops":detailed})


if __name__ == "__main__":
    inspect()
