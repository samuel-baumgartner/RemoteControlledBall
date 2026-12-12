"""Try a retained-guide receiver inserted from the outside at the short Mini560 park."""
from pathlib import Path
import sys

from lane_exact import FIXED, OWN, StageGeometry, PACKET, make_lanes, solid_metrics, toolkit
from exact_left import Part, bounds, box, moved, volume
from exact_mini import bound_gap, path_check, swept_bounds
from integrate import digest, read, write

STOCK=OWN.parent/"solidcraft-220-ball-removable-supports"
ARCHIVED=STOCK/"geometry/Mini560-short-park-receiver-trial.brep"
TOL=2e-7


def path_table(shape,scenes,translation):
    return {n:path_check(shape,s,translation) for n,s in scenes.items()}


def main(model, seed, destination, receipt):
    geo=StageGeometry(model)
    last=read(seed)[-1]
    pose=last["translation_mm"]
    assert pose==[0.,2.2,10.]
    lanes=make_lanes(geo,last)
    wires={f"lead {n} section {i+1}":s for n,(flex,guides) in lanes.items()
           for i,s in enumerate(flex+guides)}
    wires.update({n:geo.shape(n) for n in FIXED})
    packet={n:moved(geo.shape(n),pose) for n in PACKET}
    tray=packet["StepdownOpenTray"]
    base=Part.read(str(ARCHIVED))
    assert base.isValid() and len(base.Solids)==1
    z=bounds(base)[0][2]
    # The shallow inner head keeps the archived H tool corridor. The deeper
    # beam starts outboard of the tray and terminates over a bench channel.
    neck=box((19.25,76.5,z),(22.,79.5,z+1.3))
    beam=box((21.8,76.5,z-3.),(86.,79.5,z+1.3))
    receiver=base.fuse(neck).fuse(beam).removeSplitter()
    assert receiver.isValid() and len(receiver.Solids)==1 and receiver.isClosed()
    receiver.exportBrep(str(destination/"Mini560-outboard-park-receiver.brep"))
    floor=box((73.,74.8,z-6.),(120.,81.2,z-3.))
    rails=[box((73.,a,z-3.2),(120.,b,z+1.5)) for a,b in ((74.8,76.4),(79.6,81.2))]
    seat=floor.fuse(rails).removeSplitter()
    assert seat.isValid() and len(seat.Solids)==1
    seat.exportBrep(str(destination/"Mini560-outboard-bench-channel.brep"))
    r={"archive_sha256":digest(model),"park_pose_mm":pose,
       "receiver":solid_metrics(receiver),"bench_channel":solid_metrics(seat),
       "archives":{"receiver_geometry":digest(ARCHIVED)},
       "guide_leaf_used":False,"added_fasteners":0,
       "nominal_support_contacts":{},"tool_sweeps":{},"insertion_near":{},
       "untransferred_near":[],"support_certified":False}
    scenes=packet|wires
    for name,s in scenes.items():
        if bound_gap(bounds(receiver),bounds(s))>.02:
            continue
        initial=volume(receiver.common(s))
        r["nominal_support_contacts"][name]={"common_mm3":initial,
                         "gap_mm":receiver.distToShape(s)[0],
                         "up_0p03_probe_mm3":volume(moved(receiver,(0,0,.03)).common(s))}
    r["bench_support_contacts"]={
        "seated_common_mm3":volume(receiver.common(seat)),
        "seated_gap_mm":receiver.distToShape(seat)[0],
        "down_0p03_probe_mm3":volume(moved(receiver,(0,0,-.03)).common(seat)),
        "lateral_0p13_probe_mm3":volume(moved(receiver,(0,.13,0)).common(seat))}
    r["tray_lateral_stop_0p30_probe_mm3"]=volume(receiver.common(moved(tray,(.30,0,0))))
    write(receipt,r)

    # Insert the receiver 0.12 mm below the tray datum, then raise it on
    # the bench lift to the archived seat plane. The channel follows the
    # receiver in Z and is treated as a prescribed support datum.
    split_at=18.25
    a,b=bounds(receiver)
    inner=receiver.common(box(tuple(x-1 for x in a),(split_at,b[1]+1,b[2]+1)))
    outer=receiver.common(box((split_at,a[1]-1,a[2]-1),tuple(x+1 for x in b)))
    assert inner.isValid() and outer.isValid()
    assert abs(volume(inner)+volume(outer)-volume(receiver))<TOL
    approach=(-34.,0.,0.)
    enters=moved(receiver,(34.,0.,-.12))
    hull=swept_bounds(enters,approach)
    parked_shell=geo.state["InstalledPiece292"]["bbox"]
    shell_gap=parked_shell["min"][0]-max(hull[1][0],bounds(seat)[1][0])
    assert shell_gap>.9
    assert bounds(enters)[0][0]>bounds(tray)[1][0]+1.
    r["approach_from_plus_X_mm"]=34.
    r["parked_right_shell_axis_lower_mm"]=shell_gap
    r["bench_slide_supported_length_mm"]=bounds(beam)[1][0]-bounds(seat)[0][0]
    assert r["bench_slide_supported_length_mm"]>12.
    fixed={}
    exclusions=set(PACKET)
    for name,row in geo.state.items():
        if name in exclusions or name=="NominalShellEnvelope" or name.startswith("Mini560 ") and " jacket " in name:
            continue
        if name.startswith("Converter ") and int(name.split()[-1])>2:
            continue
        if bound_gap(hull,tuple(row["bbox"][k] for k in ("min","max")))>.003:
            continue
        if name not in geo.transfers["names"]:
            r["untransferred_near"].append(name)
            continue
        fixed[name]=geo.shape(name)
    for name,s in (scenes|fixed).items():
        if bound_gap(hull,bounds(s))>.003:
            continue
        for key,section in (("inner",inner),("outer",outer)):
            start=moved(section,(34.,0.,-.12))
            row=path_check(start,s,approach)
            if row["status"]=="blocked":
                stop=moved(start,tuple(x*row["fraction"] for x in approach)).common(s)
                assert stop.isValid() and volume(stop)>TOL
                row["witness"]=f"Mini560-receiver-approach-{key}-{name.replace(' ','-')}-stop.brep"
                stop.exportBrep(str(destination/row["witness"]))
            r["insertion_near"][f"{key} | {name}"]=row
    r["bench_channel_fixed_peers"]={}
    bench_bounds=swept_bounds(seat,(0,0,-.12))
    for name,row in geo.state.items():
        if name=="NominalShellEnvelope" or name in PACKET:
            continue
        if bound_gap(bench_bounds,tuple(row["bbox"][k] for k in ("min","max")))>.004:
            continue
        if name not in geo.transfers["names"]:
            r["untransferred_near"].append(name)
            continue
        r["bench_channel_fixed_peers"][name]=path_check(moved(seat,(0,0,-.12)),geo.shape(name),(0,0,.12))
    write(receipt,r)
    for i,(name,phase,tool,travel) in enumerate(toolkit(geo),1):
        blockers={}
        min_lower=float("inf")
        for other,shape in ({"receiver inner head":base,"receiver neck":neck,"receiver beam":beam,
                             "external channel":seat}|wires).items():
            outcome=path_check(tool,shape,travel)
            if outcome["status"]!="clear":
                blockers[other]=outcome
                if outcome["status"]=="blocked":
                    stop=moved(tool,tuple(v*outcome["fraction"] for v in travel)).common(shape)
                    if stop.isValid() and volume(stop)>TOL:
                        filename=f"Mini560-H-{i:02d}-{other.replace(' ','-')}-stop.brep"
                        stop.exportBrep(str(destination/filename))
                        outcome["witness"]=filename
            else:
                min_lower=min(min_lower,outcome["lower_mm"])
        r["tool_sweeps"][str(i)]={"name":name,"phase":phase,"unqualified":blockers,
                                  "minimum_clear_lower_mm":min_lower}
        write(receipt,r)
        if blockers:
            print("Mini560 H tool stop",i,name,blockers,flush=True)
    # The tray has no material below the seated pad plane. The receiver
    # rise towards intended pad contact is therefore unilateral. The tall
    # lateral stop is bounded separately by the tray's maximum X.
    tray_floor=bounds(tray)[0][2]
    assert bounds(inner)[1][2]<tray_floor+2e-6
    assert bounds(outer)[0][0]-bounds(tray)[1][0]>.1
    r["rise_against_other_peers"]={}
    for name,shape in (scenes|fixed).items():
        if name=="StepdownOpenTray":
            continue
        row=path_check(moved(receiver,(0,0,-.12)),shape,(0,0,.12))
        r["rise_against_other_peers"][name]=row
    r["park_rise_mm"]=.12
    r["bench_and_guide_loads_open"]=True
    r["nominal_receiver_geometry_certified"]= (
        not r["untransferred_near"] and
        all(v["status"]=="clear" for v in r["insertion_near"].values()) and
        all(v["status"]=="clear" for v in r["rise_against_other_peers"].values()) and
        all(v["status"]=="clear" for v in r["bench_channel_fixed_peers"].values()) and
        all(not v["unqualified"] for v in r["tool_sweeps"].values()) and
        all(v["common_mm3"]<TOL for v in r["nominal_support_contacts"].values()) and
        r["nominal_support_contacts"]["StepdownOpenTray"]["up_0p03_probe_mm3"]>0 and
        r["bench_support_contacts"]["down_0p03_probe_mm3"]>0)
    write(receipt,r)
    print("Mini560 receiver",
          {n:v["status"] for n,v in r["insertion_near"].items()},r["untransferred_near"],flush=True)


if __name__=="__main__":
    main(*(Path(p) for p in sys.argv[1:]))
