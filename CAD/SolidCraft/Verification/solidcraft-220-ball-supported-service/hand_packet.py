"""Check the indexed HandL belt, lower timing seat and journal packet together."""
from math import dist
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
sys.path[:0] = [str(OWN.parent / directory) for directory in (
    "solidcraft-220-ball-removable-supports", "solidcraft-220-ball-dual-path",
    "solidcraft-220-ball-service-closure")]

from hand_exit import require_solid, read_step, travel_map
from exact_left import BELT, CARRIER, FRAME, JOURNALS, LeftShapes, Part, V, bounds, box, check, localize, moved, volume
from exact_mini import bound_gap
from hand import witness
from integrate import WORK, digest, read, write

EPS = 2e-7
SEAT = "HandLPart030"
LOWER = (BELT,SEAT,JOURNALS[1],"HandLPart021","HandLPart023","HandLPart025","HandLPart027")
FULL = (*LOWER,JOURNALS[0],"HandLPart020","HandLPart022","HandLPart024","HandLPart026")
FRAME_NEAR = "frame"
SPAN = OWN.parent/"solidcraft-220-ball-dual-path/geometry"
SOURCE = OWN.parent/"solidcraft-220-ball-removable-supports/geometry"


def save(shape, target):
    assert shape.isValid(), str(target)
    shape.exportBrep(str(target))
    return witness(shape) | {"file":target.name}


def common(a,b):
    if bound_gap(bounds(a),bounds(b))>.001:
        return None
    if a.distToShape(b)[0]>.001:
        return None
    shape = a.common(b)
    assert shape.isNull() or shape.isValid()
    return shape if volume(shape)>EPS else None


def frame_operand(archive, metrics):
    frame = LeftShapes(archive)[FRAME]
    assert abs(volume(frame)-metrics["volume_mm3"])<.25
    assert dist(tuple(frame.Solids[0].CenterOfMass),metrics["center_of_mass"])<.004
    assert max(abs(x-y) for j,k in enumerate(("min","max")) for x,y in
               zip(bounds(frame)[j],metrics["bbox"][k],strict=True))<.004
    return frame


def keyed(ground, destination, parts):
    """Keep the genuine lower bearing reaction face and trial a straight slip key."""
    land = Part.read(str(SOURCE/"HandL-lower-reaction-shoe-trial.brep"))
    require_solid(land,"original reaction strip")
    # Test an integral long tongue on the side facing out of the lower seat.
    # The slot grants 0.05 mm transverse clearance on that tongue.
    selectors = [(-54.8,-53.65,-3.16,-2.60),(-54.0,-53.15,-3.2,-2.45),
                 (-52.0,-51.0,-3.2,-2.5),(-51.9,-50.85,-3.2,-2.65)]
    options = []
    local = localize(ground,((-56.,-17.,-5.),(-49.,-4.8,0.)),pad=.2)
    for i,(x0,x1,z0,z1) in enumerate(selectors):
        tongue = box((x0,-13.,z0),(x1,-6.6,z1))
        support = land.fuse(tongue).removeSplitter()
        if not support.isValid() or len(support.Solids)!=1:
            continue
        if volume(land.cut(support))>EPS:
            continue
        exact = {n:ob for n in (BELT,JOURNALS[1],SEAT,"HandLPart021","HandLPart023")
                 if (ob:=common(support,parts[n])) is not None}
        slot = box((x0-.05,-15.,z0-.05),(x1+.05,-6.55,z1+.05))
        engagement = volume(local.common(slot))
        options.append((sum(volume(s) for s in exact.values()),-engagement,i,support,slot,exact))
    assert options, "no connected key trial"
    _, engagement, i, support, slot, exact = min(options,key=lambda q:q[:3])
    rest = ground.cut([land,slot]).removeSplitter()
    require_solid(rest, "keyed frame trial")
    row={"candidate":i+1,"nominal_transverse_key_gap_mm":.05,
         "source_land":witness(land),"land_missing_mm3":volume(land.cut(support)),
         "retained_frame_slot_cut_mm3":-engagement,"seat_contacts":{},
         "support":save(support,destination/"HandL-keyed-lower-support-trial.brep"),
         "slot":save(slot,destination/"HandL-key-slot-cutting-envelope.brep"),
         "source_reaction_probes":[],"key_shear_probes":{},"added_screws":0,
         "captive_bench_retention_established":False}
    for n,shape in exact.items():
        row["seat_contacts"][n]=save(shape,destination/f"HandL-key-{n}-seated-common.brep")
    local_rest=localize(rest,bounds(support),pad=.2)
    row["installed_support_to_remaining_frame"]=check(support,local_rest)
    for name,delta in (("negative X",(-.08,0,0)),("positive X",(.08,0,0)),
                       ("negative Z",(0,0,-.08)),("positive Z",(0,0,.08))):
        row["key_shear_probes"][name]=check(moved(support,delta),local_rest)
    for delta in ((0,-.03,0),(0,.03,0),(0,0,-.03),(0,0,.03)):
        j=moved(parts[JOURNALS[1]],delta)
        before,after=volume(j.common(land)),volume(j.common(support))
        assert after+EPS>=before
        row["source_reaction_probes"].append({"translation_mm":delta,"source_mm3":before,"trial_mm3":after})
    return rest,support,row


def station(geometry,movers,peers,pose):
    found=[]
    unresolved=[]
    for n in movers:
        placed = moved(geometry[n],pose)
        limits=bounds(placed)
        for name,peer in peers.items():
            if bound_gap(limits,bounds(peer))>.001:
                continue
            try:
                if name==FRAME_NEAR:
                    peer=localize(peer,limits,pad=.06)
                    if not peer.Solids:
                        continue
                overlap=common(placed,peer)
            except (AssertionError,RuntimeError) as exc:
                unresolved.append([n,name,type(exc).__name__])
                continue
            if overlap is not None:
                found.append((n,name,overlap))
    return found,unresolved


def bundle(archive, destination, receipt):
    exported=read(WORK/"hand-source.json")
    assert exported["archive_sha256"]==digest(archive)
    metrics=exported["home"]
    shapes={}
    unqualified={}
    operands=LeftShapes(archive)
    focus={*FULL,CARRIER,"HandLPart005","HandLPart009","HandLPart012","HandLPart013",
           "HandLPart014","HandLPart015","HandLPart016","HandLPart017","HandLPart028",
           "HandLPart029","HandLAnchorScrew","HandLAnchorScrew001","HandLCaptiveHub",
           "HandLCaptiveLock","PitchLPart021","PitchLPart022","PitchLPart023"}
    for n,m in metrics.items():
        if n==FRAME:
            continue
        if n=="HandLAnchorScrew001":
            m=exported["parked_anchor"]
        if n not in focus:
            unqualified[n]=[m["bbox"]["min"],m["bbox"]["max"]]
            continue
        try:
            shapes[n]=read_step(WORK/"hand",n,m)
        except (AssertionError,RuntimeError):
            try:
                candidate=operands[n]
                require_solid(candidate,n)
                assert abs(volume(candidate)-m["volume_mm3"])<max(.02,volume(candidate)*.0006)
                assert dist(tuple(candidate.Solids[0].CenterOfMass),m["center_of_mass"])<.004
                assert max(abs(a-b) for i,k in enumerate(("min","max")) for a,b in
                           zip(bounds(candidate)[i],m["bbox"][k],strict=True))<.004
                shapes[n]=candidate
            except (AssertionError,RuntimeError,KeyError):
                unqualified[n]=[m["bbox"]["min"],m["bbox"]["max"]]
    assert set(FULL)|{CARRIER}<=set(shapes), sorted(set(FULL)-set(shapes))
    print("HandL bound exact operands",len(shapes),"screen-only peers",sorted(unqualified),flush=True)
    source=frame_operand(archive,metrics[FRAME])
    guard=Part.read(str(SPAN/"HandLGuardedSpan.brep"))
    disk=Part.read(str(SPAN/"HandLExactSpan.brep"))
    cuts=localize(source,bounds(guard)).common(guard)
    assert len(cuts.Solids)==4
    opened=source.cut(guard).removeSplitter()
    require_solid(opened,"optimistically opened frame")
    control=localize(source,bounds(disk)).common(disk)
    assert len(control.Faces)==4 and not localize(opened,bounds(disk)).common(disk).Vertexes
    r={"archive_sha256":digest(archive),"datum":"native post-F indexed service seat",
       "guarded_four_crossings":save(cuts,destination/"HandL-four-crossing-occupancy.brep"),
       "source_positive_span":save(control,destination/"HandL-original-positive-span.brep"),
       "topology_clearance_granted_in_trial":True,
       "stock_installed_anchor_exit_and_restore":exported["anchor_return"],
       "unqualified_fixed_transfers":sorted(unqualified),
       "trials":[],"qualified_complete_release":False,
       "release_order_proposed":["seat existing bench support","withdraw revised anchor +Y30",
           "free shaft/tool obstructions on their supports","open the four frame crossings",
           "retain lower seat, journals and indexed belt on a common carrier",
           "translate packet on the chosen leg and reverse"],
       "support_and_preceding_tool_access_certified":False}
    # Keep actual fixed peers for the hard-stop trials, including both the
    # upper stack and nested shaft whenever they are outside the packet.
    legs=((0.,-.25,0.),(0.,-.5,0.),(0.,-2.,0.))
    for variant, movers, ground, support in (
        ("stock-lower",LOWER,opened,None),
        ("both-journals",FULL,opened,None),
        ("keyed-lower",LOWER,None,"keyed lower support"),
    ):
        if support:
            ground,shapes[support],r["keyed_support"]=keyed(opened,destination,shapes)
            movers=(*movers,support)
        fixed={n:s for n,s in shapes.items() if n not in movers}
        fixed[FRAME_NEAR]=ground
        near_frame=localize(ground,((-67.,-26.,-14.),(-47.,43.,74.)),pad=0.)
        fixed[FRAME_NEAR]=near_frame
        trial={"variant":variant,"components":list(movers),"fixed_peers":list(fixed),"stations":[]}
        r["trials"].append(trial)
        trial["assembly"]=save(Part.makeCompound([shapes[n] for n in movers]),
                               destination/f"HandL-{variant}-packet.brep")
        for i,pose in enumerate(legs[:1] if variant=="both-journals" else legs):
            found,unknown=station(shapes,movers,fixed,pose)
            for n in movers:
                mins,maxs=bounds(moved(shapes[n],pose))
                for name,extent in unqualified.items():
                    if bound_gap((mins,maxs),extent)<=.001:
                        unknown.append([n,name,"unqualified CAD transfer"])
            flank=sorted(found,key=lambda t:(-volume(t[2]),t[0],t[1]))
            row={"translation_mm":pose,"source_and_inverse_same_pose":True,
                 "positive_count":len(found),"positives":{f"{a} | {b}":witness(s) for a,b,s in flank},
                 "unresolved":unknown}
            if flank:
                a,b,w=flank[0]
                k=f"{a} | {b}"
                row["positives"][k]=save(w,destination/f"HandL-{variant}-{i+1:02}-strongest-stop.brep")
            key=f"{JOURNALS[1]} | {FRAME_NEAR}"
            lower=next((s for x,y,s in found if f"{x} | {y}"==key),None)
            if i==0 and lower is not None and "file" not in row["positives"][key]:
                row["positives"][key]=save(lower,destination/f"HandL-{variant}-lower-land-first-stop.brep")
            trial["stations"].append(row)
            write(receipt,r)
            print("HandL",variant,pose,len(found),unknown,flush=True)
        # Full guarded first release leg for the lower journal and the paired
        # timing seat against the remaining frame. Any exact positive stops
        # certify rejection for both directions; unclear cells stay explicit.
        if variant!="both-journals":
            mapped={n:travel_map(shapes[n],{FRAME_NEAR:ground},(0.,-2.,0.),destination,
                                 f"{variant}-{n}-radial") for n in (JOURNALS[1],SEAT)}
            trial["local_interval_witnesses"]=mapped
        write(receipt,r)


if __name__=="__main__":
    bundle(*(Path(s) for s in sys.argv[1:]))
