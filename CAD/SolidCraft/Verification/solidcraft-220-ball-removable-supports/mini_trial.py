"""Releasable Mini560 guide, shorter park, and connected route witnesses."""
from math import pi
from pathlib import Path
import sys

from hand_exit import OWN, WORK, Part, V, bounds, box, check, digest, moved, read, volume, witness, write
from exact_mini import StageGeometry, WIRE_NAMES, bound_gap, path_check, swept_bounds, toolkit
from wire import (END, PAD, add, exact_environment, exact_pairs, geometry_rows,
                  length, points, route, route_solid)

PARK = (0.,2.2,10.)
LIFT = (0.,0.,6.)
GROUP_PREFIX = ("Converter A section ", "Converter B section ")
PACKET = ("StepdownOpenTray","StepdownStock","StepdownKeeper","Mini560 provisional component envelope",
          "StepdownKeeperScrew","StepdownKeeperScrew001")
POSITIVITY = 2e-7


def nearest_peers(geo, shape, shift, omit=()):
    for n,row in geo.state.items():
        if n=="NominalShellEnvelope" or n in omit:
            continue
        upper=tuple(row["bbox"][i] for i in ("min","max"))
        if bound_gap(swept_bounds(shape, shift),upper)>.025:
            continue
        if n not in geo.transfers["names"]:
            yield n,None
        else:
            yield n,geo.shape(n)


def audited_path(shape, peers, shift):
    results={}
    for n,solid in peers:
        if solid is None:
            results[n]={"status":"unresolved","reason":"near body unavailable"}
            continue
        if bound_gap(swept_bounds(shape,shift),bounds(solid))>.025:
            continue
        results[n]=path_check(shape,solid,shift)
    return results


def split_guide(geo, folder):
    tray=geo.shape("StepdownOpenTray")
    guide=tray.common(box((-31.20,60.,34.),(-27.20,73.,42.25))).removeSplitter()
    kerf=box((-27.20,60.,34.),(-27.10,73.,42.25))
    remainder=tray.cut([guide,kerf]).removeSplitter()
    assert guide.isValid() and guide.isClosed() and len(guide.Solids)==1
    assert remainder.isValid() and remainder.isClosed() and len(remainder.Solids)==1
    assert volume(remainder.common(guide))<POSITIVITY
    guide.exportBrep(str(folder/"Mini560-guide-leaf-trial.brep"))
    remainder.exportBrep(str(folder/"Mini560-open-guide-tray-trial.brep"))
    result={"guide":witness(guide),"remainder":witness(remainder),"nominal_kerf_mm":.1,
            "axial_extent_mm":bounds(guide)[1][0]-bounds(guide)[0][0],"retention_and_print_throat_qualified":False,
            "loss_mm3":volume(tray)-volume(guide)-volume(remainder),"path_trials":[]}
    for shift in ((0.,0.,-6.),(0.,0.,6.)):
        peers=[("opened tray",remainder),
               *nearest_peers(geo,guide,shift,omit={"StepdownOpenTray"})]
        rows=audited_path(guide,peers,shift)
        for n,r in rows.items():
            if r["status"]!="blocked":
                continue
            peer=dict(peers)[n]
            clash=moved(guide,tuple(v*r["fraction"] for v in shift)).common(peer)
            assert clash.isValid() and volume(clash)>POSITIVITY
            filename=f"Mini560-guide-{'down' if shift[2]<0 else 'up'}-{n}-stop.brep"
            clash.exportBrep(str(folder/filename))
            r["file"]=filename
        result["path_trials"].append({"translation_mm":shift,
                                     "same_pose_set_forward_and_inverse":True,"near_peers":rows,
                                     "translation_certified":all(v["status"]=="clear" for v in rows.values())})
    return result,remainder


def park_receiver(geo, folder):
    tray=moved(geo.shape("StepdownOpenTray"),PARK)
    z=bounds(tray)[0][2]
    pads=[]
    reactions=[]
    for lane,xs in (("left",(-12.,-8.,-4.)),("right",(4.,8.,12.))):
        ranked=[]
        for x in xs:
            for y in (57.,60.,63.,66.,69.,72.,75.,78.):
                pad=box((x-2.,y-2.,z-1.2),(x+2.,y+2.,z))
                force=volume(moved(pad,(0.,0.,.03)).common(tray))
                ranked.append((force,x,y,pad))
        overlap,x,y,pad=max(ranked,key=lambda r:r[:3])
        assert overlap>1e-3 and volume(pad.common(tray))<POSITIVITY
        pads.append(pad)
        reactions.append({"side":lane,"xy_mm":[x,y],"seat_z_mm":z,
                          "vertical_probe_mm":.03,"press_area_mm2":overlap/.03})
    # A single connected, print-thickness receiver links both support pads.
    left,right=reactions
    lx,ly=left["xy_mm"]
    rx,ry=right["xy_mm"]
    rail=box((lx-2.,min(ly,ry)-2.,z-1.55),(rx+2.,max(ly,ry)+2.,z-.25))
    datum=18.05+.25
    side_choices=[]
    for y in (57.,60.,63.,66.,69.,72.,75.,78.):
        stop_probe=box((datum,y-2.,z-.5),(datum+1.5,y+2.,z+3.0))
        gap=tray.distToShape(stop_probe)[0]
        overlap=volume(moved(tray,(.31,0.,0.)).common(stop_probe))
        if overlap>POSITIVITY:
            side_choices.append((gap,y,stop_probe))
    assert side_choices
    side_gap,stop_y,stop=min(side_choices,key=lambda row:row[:2])
    extension=box((rx-1.,min(ry,stop_y)-2.,z-1.55),(datum+1.5,max(ry,stop_y)+2.,z-.25))
    receiver=rail.fuse([*pads,extension,stop]).removeSplitter()
    assert receiver.isValid() and receiver.isClosed() and len(receiver.Solids)==1
    assert volume(receiver.common(tray))<POSITIVITY
    receiver.exportBrep(str(folder/"Mini560-short-park-receiver-trial.brep"))
    h={}
    h_lower=[]
    for i,(n,phase,solid,travel) in enumerate(toolkit(geo),1):
        r=path_check(solid,receiver,travel)
        if r["status"]!="clear":
            if r["status"]=="blocked":
                overlap=moved(solid,tuple(v*r["fraction"] for v in travel)).common(receiver)
                assert overlap.isValid() and volume(overlap)>POSITIVITY
                filename=f"Mini560-short-park-H-{i:02d}-stop.brep"
                overlap.exportBrep(str(folder/filename))
                r["file"]=filename
            h[f"{i} | {n} | {phase}"]=r
        else:
            h_lower.append(r["lower_mm"])
    near={}
    for n,s in nearest_peers(geo,receiver,(0.,0.,0.),omit=set(PACKET)|set(WIRE_NAMES)):
        if s is None:
            near[n]={"status":"unresolved"}
            continue
        exact=check(receiver,s)
        if exact.get("overlap_mm3",0)>POSITIVITY:
            overlap=receiver.common(s)
            filename=f"Mini560-short-park-receiver-{n}-stop.brep"
            overlap.exportBrep(str(folder/filename))
            exact["file"]=filename
        near[n]=exact
    lateral_probe=volume(moved(tray,(.30,0.,0.)).common(stop))
    stop_gap=tray.distToShape(stop)[0]
    return {"receiver":witness(receiver),"reactions":reactions,"stop_nominal_X_gap_mm":.25,
            "pad_height_mm":1.2,"minimum_rectangular_bridge_height_mm":1.3,"stop_width_X_mm":1.5,
            "H_stops_or_unresolved":h,"H_clear_pair_count":len(h_lower),"H_minimum_lower_mm":min(h_lower),
            "stop_actual_nominal_gap_mm":stop_gap,"stop_y_mm":stop_y,"stop_positive_X_0p30_probe_mm3":lateral_probe,"nearest_fixed_peers":near,
            "support_approach_attachment_and_load_qualified":False}


def candidates(lanes,pose,retained,lane):
    from scipy.spatial import cKDTree
    data=lanes[lane]
    out=[]
    for prefix in (3,5):
        start,tangent,used=data["prefix"][prefix]
        for add_mm in (-2.,0.,2.):
            required=data["flexible"]+add_mm-used
            target=data["seam"] if retained else data["target"]
            if retained:
                required-=data["tray_jacket"]
            for i in range(24):
                runoff=0. if retained else data["exit_runoff"]
                try:
                    recipe=route(start,tangent,add(target,pose),required,i*pi/12,runoff)
                except ValueError:
                    continue
                if recipe is not None:
                    coordinates=points(recipe)
                    out.append({"prefix":prefix,"add":add_mm,"orientation":i,"recipe":recipe,
                                "points":coordinates,"tree":cKDTree(coordinates)})
    return out


def station(geo, lanes, pose, tray, retained, folder):
    options={lane:candidates(lanes,pose,retained,lane) for lane in "AB"}
    best={}
    for a in options["A"]:
        for b in options["B"]:
            key=(a["add"],b["add"])
            separation=float(b["tree"].query(a["points"])[0].min())
            rank=(separation,-a["prefix"],-b["prefix"],-a["orientation"],-b["orientation"])
            if key not in best or rank>best[key][0]:
                best[key]=(rank,a,b)
    if not best:
        return {"pose_mm":pose,"keep_five_guides":retained,"geometric_options":{n:len(v) for n,v in options.items()},
                "tested_pairs":[],"continuous_qualification":False}
    ranked=sorted(best.values(),key=lambda r:r[0],reverse=True)
    trials=[]
    # Keep the lead pair fixed at its original cut lengths where the finite
    # family allows it. Explore lengths jointly, without moving the pads.
    if (0.,0.) in best:
        first=best[(0.,0.)]
        ranked=[first]+[v for v in ranked if v is not first]
    for rank,a,b in ranked[:2]:
        selected={"A":a["prefix"],"B":b["prefix"]}
        solids={n:[route_solid(s) for s in r["recipe"]] for n,r in zip("AB",(a,b),strict=True)}
        fixed={n:[moved(geo.shape(f"Mini560 {n} jacket {i:02}"),pose) for i in range(1,6)]
               for n in "AB"} if retained else {"A":[],"B":[]}
        pair=exact_pairs(solids["A"]+fixed["A"],solids["B"]+fixed["B"])
        poses={}
        for n in "AB":
            env=exact_environment(geo,solids[n]+fixed[n],pose,selected,n)
            # The transfer checker sees the stock tray. Re-evaluate its
            # positives against the actual trial tray and preserve the rest.
            env["positives"]={k:v for k,v in env["positives"].items() if not k.endswith(" | StepdownOpenTray")}
            tray_common=[]
            for i,s in enumerate(solids[n]+fixed[n],1):
                if bound_gap(bounds(s),bounds(tray))>.001:
                    continue
                common=s.common(tray)
                assert common.isNull() or common.isValid()
                if volume(common)>POSITIVITY:
                    tray_common.append((i,common))
            if tray_common:
                label="short-park" if pose==PARK else "first-lift"
                mode="retained" if retained else "released"
                filename=f"Mini560-{label}-{mode}-{n}-{a['add']:g}-{b['add']:g}-tray-stop.brep"
                Part.makeCompound([s for _,s in tray_common]).exportBrep(str(folder/filename))
                env["tray_positives"]={"file":filename,"segment_common_mm3":{str(i):volume(s) for i,s in tray_common}}
            if env["positives"]:
                k, evidence=max(env["positives"].items(),key=lambda row:row[1]["overlap_mm3"])
                index,peer=k.split(" | ",1)
                fixed_peer=geo.shape(peer)
                if peer in PACKET or " pad exit " in peer:
                    fixed_peer=moved(fixed_peer,pose)
                common=(solids[n]+fixed[n])[int(index)-1].common(fixed_peer)
                assert common.isValid() and abs(volume(common)-evidence["overlap_mm3"])<2e-6
                label="short-park" if pose==PARK else "first-lift"
                mode="retained" if retained else "released"
                filename=f"Mini560-{label}-{mode}-{n}-{a['add']:g}-{b['add']:g}-peer-stop.brep"
                common.exportBrep(str(folder/filename))
                evidence["geometry"]=filename
            poses[n]=env
        trials.append({"length_deltas_from_installed_mm":{"A":a["add"],"B":b["add"]},
                       "prefix_section":selected,"sampled_centerline_gap_mm":rank[0],"exact_between_lanes":pair,
                       "full_male_to_pad_length_mm":{n:lanes[n]["flexible"]+lanes[n]["formed"]+r["add"]
                                                     for n,r in zip("AB",(a,b),strict=True)},
                       "recipe":{n:r["recipe"] for n,r in zip("AB",(a,b),strict=True)},
                       "lengths_checked_mm":{n:length(r["recipe"]) for n,r in zip("AB",(a,b),strict=True)},
                       "environment":poses})
    return {"pose_mm":pose,"keep_five_guides":retained,"geometric_options":{n:len(v) for n,v in options.items()},
            "tested_pairs":trials,"continuous_qualification":False}


def main(source, folder, output):
    geo=StageGeometry(source)
    lanes=dict(geometry_rows(source))
    padded=read(WORK/"mini-padding.json")
    assert padded["source_sha256"]==digest(source)
    result={"source_sha256":digest(source),"padded_jacket_diameter_mm":2*PAD,"minimum_radius_mm":8.,
            "park_pose_mm":PARK,"station_trials":[],"connected_forward_reverse_qualified":False}
    path=output/"Mini560-short-park.json"
    result["guide"],open_tray=split_guide(geo,folder)
    write(path,result)
    print("Mini560 guide", [r["translation_certified"] for r in result["guide"]["path_trials"]],flush=True)
    result["receiver"]=park_receiver(geo,folder)
    write(path,result)
    print("Mini560 receiver",len(result["receiver"]["H_stops_or_unresolved"]),flush=True)
    for pose,retained in ((PARK,True),(LIFT,True),(PARK,False),(LIFT,False)):
        tray=moved(geo.shape("StepdownOpenTray") if retained else open_tray,pose)
        result["station_trials"].append(station(geo,lanes,pose,tray,retained,folder))
        write(path,result)
        print("Mini560",pose,retained,len(result["station_trials"][-1]["tested_pairs"]),flush=True)


if __name__=="__main__":
    main(*(Path(s) for s in sys.argv[1:]))
