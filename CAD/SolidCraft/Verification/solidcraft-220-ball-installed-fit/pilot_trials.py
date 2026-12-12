"""Try entry-pilot extensions in scratch and measure remaining support geometry."""
from math import pi
from pathlib import Path
import sys

from current import BASE, FRAME, MODEL, WORK, digest, read, write
from geometry_check import Part, V, bounds, box, common, shape, volume
from screw_sections import annulus, axis_section, cylinder


def checked_cut(s,t):
    r=s.cut(t).removeSplitter()
    assert r.isValid() and all(x.isClosed() for x in r.Solids)
    return r


def trial(r,folder):
    n=r["screw"]
    x,y=r["axis_xy_mm"]
    under,tip=r["underhead_z_mm"],r["tip_z_mm"]
    R,rs=r["head_radius_mm"],r["shaft_radius_mm"]
    frame=shape("interfaces",FRAME)
    screw=shape("interfaces",n)
    lo,hi=r["axis_occupied_z_intervals_mm"][0]
    pilot=next(f for f in r["local_coaxial_cylinder_faces"] if abs(f["radius_mm"]-1.18)<1e-8)
    radius=pilot["radius_mm"]
    candidate_lo=under-.024
    # Stop within the existing pilot. Preserve its inboard extent and floor.
    candidate_hi=hi+.024
    local=common(frame,box((x-R-1,y-R-1,under-.5),(x+R+1,y+R+1,tip+3.)))
    tool=cylinder(x,y,radius,candidate_lo,candidate_hi)
    cut=checked_cut(local,tool)
    excision=common(local,tool)
    assert excision.Solids and volume(excision)>0
    added=volume(cut.cut(local))
    assert added<2e-6
    fn=n+"-scratch-pilot-removed.brep"
    excision.exportBrep(str(folder/fn))
    core=cylinder(x,y,radius-.024,under-.01,tip+.024)
    baseline_core=volume(common(local,core))
    trial_core=volume(common(cut,core))
    # Advance from the pilot side only partway towards the entry. It leaves
    # positive occupancy for the same centered probe.
    short_from=(lo+hi)/2
    short_tool=cylinder(x,y,radius,short_from,candidate_hi)
    short_stock=checked_cut(local,short_tool)
    bad=common(short_stock,core)
    assert volume(bad)>2e-6
    bad_fn=n+"-bad-depth-common.brep"
    bad.exportBrep(str(folder/bad_fn))
    assert baseline_core>trial_core
    # Geometric wall support in the original cylindrical engagement band.
    engage_lo=hi+.05
    engage_hi=tip-.024
    assert engage_hi>engage_lo
    walls=[]
    for thickness in (.10,.25,.50,1.0):
        outer=cylinder(x,y,radius+thickness,engage_lo,engage_hi)
        band=outer.cut(cylinder(x,y,radius,engage_lo,engage_hi))
        area=volume(common(band,cut))
        walls.append({"radial_thickness_mm":thickness,"ideal_annulus_mm3":volume(band),
                      "frame_retained_mm3":area,"complete":abs(area-volume(band)) < 2e-6})
    seat_trials=[]
    gauge=annulus(x,y,rs,R,under)
    for peer in (FRAME,"InstalledV79V78BatterySaddle","InstalledV79V78LowerShieldTray"):
        solid=local if peer==FRAME else shape("interfaces",peer)
        q=gauge.distToShape(solid)
        seat_trials.append({"peer":peer,"underhead_minimum_distance_mm":q[0],
                            "nearest_from_and_to_mm":[[tuple(p) for p in v] for v in q[1][:3]],
                            "nominal_seat_area_mm2":common(gauge,solid).Area,
                            "head_envelope_common_mm3":volume(common(solid,cylinder(
                                x,y,R,bounds(screw)[0][2],under)))})
    next_axis=[z for z in r["axis_occupied_z_intervals_mm"] if z[0]>tip]
    return {"screw":n,"disposition":"scratch only",
            "geometry_classification":"approach-side interrupted minor pilot; modeled screw tip itself is in the existing pilot",
            "pilot_radius_mm":radius,"existing_pilot_cylindrical_face":pilot,
            "tip_axial_gap_to_next_center_material_mm":next_axis[0][0]-tip if next_axis else None,
            "existing_centerline_floor_z_mm":next_axis[0] if next_axis else None,
            "existing_centerline_floor_thickness_mm":next_axis[0][1]-next_axis[0][0] if next_axis else None,
            "axis_search_end_z_mm":tip+2.5,"shortening_limits":{
                "maximum_tip_to_avoid_first_axis_obstruction_z_mm":lo,
                "original_pilot_start_z_mm":hi,
                "engagement_in_existing_pilot_if_shortened_to_avoid_center_mm":0.},
            "scratch_extension_z_mm":[candidate_lo,candidate_hi],
            "scratch_true_removed_mm3":volume(excision),"scratch_added_mm3":added,
            "pilot_core_radius_mm":radius-.024,"baseline_pilot_core_common_mm3":baseline_core,
            "scratch_pilot_core_common_mm3":trial_core,
            "scratch_center_axis_occupancy_z_mm":axis_section(cut,x,y,under-.01,tip+.024),
            "scratch_shaft_envelope_common_mm3":volume(common(cut,screw)),
            "retained_engagement_interval_z_mm":[engage_lo,engage_hi],
            "retained_radial_wall_probes":walls,"nominal_underhead_support":seat_trials,
            "bad_depth_control":{"entry_z_mm":short_from,"pilot_core_common_mm3":volume(bad),"geometry":bad_fn},
            "scratch_removed_geometry":fn,
            "hardware_gate":"Measure actual screw minor/major diameters, plain shank/runout, tap lead and drill-point overtravel, supported head seating, usable thread depth and minimum radial wall/pull-out under assembly load."}


def radial_remainders(receipt):
    prior=read(BASE/"receipts/installed-witnesses.json")["witnesses"]
    rows=[]
    for r in prior:
        f=r.get("fastener_interface")
        if not f or r.get("candidate_overlap_mm3",0)<2e-7 or f["near_axis_material_axial_coordinates_mm"]:
            continue
        names=r["archived"]["pair"]
        n=next(n for n in names if "Screw" in n)
        posed=r["dual_path_pose"]["pose_native_metrics"][n]["bbox"]
        axis="XYZ".index(f["axis"])
        center=[(a+b)/2 for a,b in zip(posed["min"],posed["max"],strict=True)]
        direction=V(*(float(i==axis) for i in range(3)))
        lo,hi=sorted((f["tip_coordinate_mm"],f["underhead_coordinate_mm"]))
        center[axis]=lo-.01
        rad=.05*f["modeled_shank_diameter_mm"]
        g=Part.makeCylinder(rad,hi-lo+.02,V(*center),direction)
        file=BASE/"geometry"/r["dual_path_pose"]["geometry"]
        s=Part.read(str(file))
        assert abs(volume(s)-r["candidate_overlap_mm3"])<2e-6
        probe=volume(common(s,g))
        rows.append({"pair":names,"source_common":str(file.relative_to(BASE)),
                     "source_common_sha256":digest(file),"complete_shaft_interval_mm":[lo,hi],
                     "core_radius_mm":rad,"exact_core_common_mm3":probe,
                     "status":"radial-envelope-only at this probe radius; thread interface remains unqualified"
                     if probe<2e-7 else "positive near-axis occupancy identified by continuous core probe"})
    assert len(rows)==8
    return rows


if __name__=="__main__":
    folder=Path(sys.argv[1])
    receipt=read(WORK/"interfaces-exact.json")
    result={"archive_sha256":digest(MODEL),"radial_occupation":radial_remainders(receipt),
            "pilot_trials":[]}
    for row in receipt["center_stops"]:
        result["pilot_trials"].append(trial(row,folder))
        write(WORK/"pilot-trials.json",result)
