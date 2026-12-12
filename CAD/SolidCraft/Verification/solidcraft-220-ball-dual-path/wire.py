"""Check both constant-length converter leads at the actual jacket interfaces."""
from math import cos, dist, pi, sin
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent.parent / "solidcraft-220-ball-service-closure"
sys.path.insert(0, str(BASE))
from mini_reserve import (GROUP, PAD, RADIUS, STATIONS, StageGeometry, V, add,
                          arc_from_tangents, bound_gap, bounds, check, dot, excess_angle,
                          length, localize, moved, path_check, prefix_sections, route_solid,
                          scale, sub, support_bound, toolkit, unit, Part)
from exact_mini import WIRE_NAMES
from integrate import MINI, digest, doc, read, write
from route_geometry import cross

END = (1.,0.,0.)
SHAPE_TOL = 2e-7


def geometry_rows(model):
    features = {f["name"]:f for f in doc(model)["features"]}
    route = read(MINI/"continuous-replay.json")["wire_route"]
    for lane in "AB":
        pieces = [features[f"Mini560 {lane} {kind} {idx:02}"]
                  for kind, idx in (("jacket",1),("jacket",5),("pad exit",1),("pad exit",3))]
        seam, end, formed, pad = pieces
        finish = add(end["base"],scale(end["axis"],float(end["height"])))
        assert dist(finish,formed["base"])<1e-7 and dist(finish,route[lane]["jacket_exit_mm"])<1e-7
        assert tuple(end["axis"])==tuple(formed["axis"])==END
        assert pad["axis"]==route[lane]["end_tangent"]
        prefix = prefix_sections(features,lane)
        flexible=route[lane]["nominal_male_to_pad_mm"]-route[lane]["formed_unjacketed_end_mm"]
        flexible += 6. if lane=="B" else 0.
        remaining_tray = length_of_jacket(features,lane)
        yield lane, {"prefix":prefix,"flexible":flexible,"formed":route[lane]["formed_unjacketed_end_mm"],
                     "seam":seam["base"],"target":finish,"tray_jacket":remaining_tray,
                     "exit_runoff":float(end["height"]), "pad_axis":pad["axis"]}


def length_of_jacket(features,lane):
    from math import radians
    pieces=[features[f"Mini560 {lane} jacket {i:02}"] for i in range(1,6)]
    return sum(float(f["height"]) if f["type"]=="cylinder" else
               RADIUS*abs(radians(float(f["angle"].replace("(","").replace(")",""))))
               for f in pieces)


def route(start,tangent,target,required,orientation,runoff=0.):
    """Two endpoint arcs and three distributed S excursions with fixed total length."""
    end = sub(target,scale(END,runoff))
    u=unit(sub(end,start))
    for _ in range(55):
        initial,p=arc_from_tangents(start,tangent,u)
        final,delta=arc_from_tangents((0.,0.,0.),u,END)
        q=sub(end,delta)
        u=unit(sub(q,p))
    axis=unit(cross(u,(1.,0.,0.)))
    lateral=add(scale(axis,cos(orientation)),scale(cross(u,axis),sin(orientation)))
    span=dist(q,p)
    unlooped=length([a for a in (initial,final) if a])+span+runoff
    excess=required-unlooped
    if excess<=0. or excess >= 12*RADIUS*(pi/2-1):
        return None
    angle=excess_angle(excess/3)
    straight=(span-12*RADIUS*sin(angle))/4
    if straight<=.005:
        return None
    sections=[initial] if initial else []
    pos=p
    for i in range(4):
        next_pos=add(pos,scale(u,straight))
        sections.append(("line",pos,next_pos,straight))
        pos=next_pos
        if i==3:
            break
        offsets = (0.,angle,0.,-angle,0.)
        for a,b in zip(offsets,offsets[1:]):
            d0=add(scale(u,cos(a)),scale(lateral,sin(a)))
            d1=add(scale(u,cos(b)),scale(lateral,sin(b)))
            arc,pos=arc_from_tangents(pos,d0,d1)
            sections.append(arc)
    assert dist(pos,q)<1e-8
    if final:
        sections.append(("arc",add(final[1],q),*final[2:]))
    if runoff:
        sections.append(("line",end,target,runoff))
    assert abs(length(sections)-required)<1e-7
    return sections


def points(recipe):
    from numpy import array, cos as npcos, linspace, sin as npsin
    result=[]
    for kind,*s in recipe:
        if kind=="line":
            a,b,span=s
            t=linspace(0,1,max(2,int(span/.55)+2))[:,None]
            result.extend(array(a)+t*(array(b)-array(a)))
        else:
            center,radial,tangent,ang,radius=s
            t=linspace(0,ang,max(2,int(radius*ang/.55)+2))[:,None]
            result.extend(array(center)+radius*(npcos(t)*array(radial)+npsin(t)*array(tangent)))
    return array(result)


def options(data,pose,tray):
    from scipy.spatial import cKDTree
    rows=[]
    cap_penalties={}
    for prefix in (3,5):
        start,tan,spent=data["prefix"][prefix]
        budget=data["flexible"]-spent
        for runout in (data["exit_runoff"],2.,4.,8.):
            for index in range(24):
                theta=index*pi/12
                recipe=route(start,tan,add(data["target"],pose),budget,theta,runout)
                if recipe:
                    key=prefix,runout
                    if key not in cap_penalties:
                        cap_penalties[key]=sum(check(route_solid(seg),tray,measure_clearance=False)
                                               .get("overlap_mm3",0.) for seg in recipe[-2:])
                    pts=points(recipe)
                    rows.append((pts,cKDTree(pts),prefix,runout,index,cap_penalties[key],recipe))
    return rows


def exact_pairs(a,b):
    floor=float("inf")
    stops={}
    for i,sa in enumerate(a):
        for j,sb in enumerate(b):
            lower=bound_gap(bounds(sa),bounds(sb))
            if lower>=.1:
                floor=min(floor,lower)
                continue
            row=check(sa,sb)
            floor=min(floor,row.get("gap_mm",row.get("gap_lower_mm",0.)))
            if row.get("overlap_mm3",0)>SHAPE_TOL:
                stops[f"{i+1} | {j+1}"]=row
    return {"min_gap_or_bound_mm":floor,"positive_common":stops}


def exact_environment(root,solids,pose,selected,lane):
    state = root.state
    transfer = set(root.transfers["names"])
    moving = set(GROUP) | {n for n in WIRE_NAMES if " pad exit " in n}
    found={}
    unknown=set()
    for i,s in enumerate(solids):
        limits=bounds(s)
        for n, row in state.items():
            if n=="NominalShellEnvelope" or n.startswith("Mini560 ") and " jacket " in n:
                continue
            if n.startswith("Converter ") and " section " in n:
                side = n.split()[1]
                if int(n.split()[-1])>=selected[side]:
                    continue
                if side==lane and i==0 and int(n.split()[-1])==selected[side]-1:
                    # C1 terminal cap at the unchanged retained upstream piece.
                    continue
            delta=pose if n in moving else (0.,0.,0.)
            corner=tuple(add(row["bbox"][key],delta) for key in ("min","max"))
            if bound_gap(limits,corner)>.004:
                continue
            if n not in transfer:
                unknown.add(n)
                continue
            peer=moved(root.shape(n),delta) if n in moving else root.shape(n)
            local=localize(peer,limits,pad=.02)
            if not local.Solids:
                continue
            row=check(s,local,measure_clearance=False)
            if row.get("overlap_mm3",0)>SHAPE_TOL:
                found[f"{i+1} | {n}"]=row
    return {"positives":found,"untransferred_near":sorted(unknown)}


def test(model,folder):
    root=StageGeometry(model)
    lanes=dict(geometry_rows(model))
    figures={"source_sha256":digest(model),"R8_radius_mm":RADIUS,"guarded_diameter_mm":2*PAD,
             "actual_jacket_to_formed_exit_tangent":END,
             "actual_pad_tangent":{k:v["pad_axis"] for k,v in lanes.items()},
             "selected_lengths_mm":{k:v["flexible"]+v["formed"] for k,v in lanes.items()},
             "fixed_tray_side_jackets":{},"stations":[]}
    park=STATIONS[-1]
    for lane,data in lanes.items():
        out=[]
        for index in (1,3,5):
            start,tang,spent=data["prefix"][index]
            target=add(data["seam"],park)
            bound=support_bound(start,target,tang,END,start_runoff=0.,finish_runoff=0.)
            available=data["flexible"]-spent-data["tray_jacket"]
            out.append({"first_adjustable_section":index,"received_seam_mm":target,
                        "remaining_flex_mm":available,"length_lower_bound":bound,
                        "shortfall_mm":bound["lower_mm"]-available})
        assert all(o["shortfall_mm"]>0 for o in out)
        figures["fixed_tray_side_jackets"][lane]=out
    write(folder/"Mini560-joint-stations.json",figures)
    for pose in (STATIONS[0],STATIONS[-1]):
        tray=moved(root.shape("StepdownOpenTray"),pose)
        choices_a,choices_b=(options(lanes[name],pose,tray) for name in "AB")
        ranks=[]
        for i,a in enumerate(choices_a):
            for j,b in enumerate(choices_b):
                sampled=b[1].query(a[0])[0].min()
                # Use the stock guide as a hard ranking preference, after
                # screening sampled jacket clearance with 0.1 mm spare.
                eligible=float(sampled)>2*PAD+.1
                ranks.append((eligible, -(a[-2]+b[-2]),float(sampled),i,j))
        ranks.sort(reverse=True)
        row={"pose_mm":pose,"finite_route_families_checked":[len(choices_a),len(choices_b)],
             "route_pairs_ranked":len(ranks),"trials":[]}
        # A sample grid ranks candidates only. No bounds depend on the grid.
        for _,_,gap,i,j in ranks[:2]:
            a,b=choices_a[i],choices_b[j]
            selected={"A":a[2],"B":b[2]}
            solids={lane:[route_solid(s) for s in rr[-1]] for lane,rr in (("A",a),("B",b))}
            assert all(s.isValid() and len(s.Solids)==1 for group in solids.values() for s in group)
            cross_results=exact_pairs(*solids.values())
            obstacles={k:exact_environment(root,v,pose,selected,k) for k,v in solids.items()}
            r={"prefix_sections":selected,"endpoint_runoffs_mm":{"A":a[3],"B":b[3]},
               "sampled_centerline_score_mm":gap,"exact_between_jackets":cross_results,
               "terminal_tray_contact_rank_mm3":{"A":a[-2],"B":b[-2]},
               "stage_placed_peer_checks":obstacles,
               "exact_span_lengths_mm":{"A":length(a[-1]),"B":length(b[-1])},
               "recipes":{"A":a[-1],"B":b[-1]}}
            if not row["trials"]:
                for key,group in solids.items():
                    tag="first-lift" if pose==STATIONS[0] else "external-park"
                    Part.makeCompound(group).exportBrep(str(folder/f"Mini560-{key}-{tag}.brep"))
                    obstructions=[s.common(tray) for s in group if bound_gap(bounds(s),bounds(tray))<.004]
                    common_solids=[solid for overlap in obstructions for solid in overlap.Solids
                                   if solid.Volume>SHAPE_TOL]
                    if common_solids:
                        Part.makeCompound(common_solids).exportBrep(str(folder/f"Mini560-{key}-{tag}-tray-stop.brep"))
                if pose==STATIONS[-1] and not cross_results["positive_common"]:
                    r["H_wire_checks"]={}
                    for name,phase,shape,delta in toolkit(root):
                        for key,group in solids.items():
                            for sidx,peer in enumerate(group):
                                result=path_check(shape,peer,delta)
                                if result["status"]!="clear":
                                    r["H_wire_checks"][f"{name} | {phase} | {key}{sidx+1}"]=result
            row["trials"].append(r)
        figures["stations"].append(row)
        write(folder/"Mini560-joint-stations.json",figures)
        print("Checked Mini560 station",pose,len(ranks),flush=True)


if __name__=="__main__":
    test(*(Path(p) for p in sys.argv[1:]))
