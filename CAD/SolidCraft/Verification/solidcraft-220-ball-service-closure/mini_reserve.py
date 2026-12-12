"""Try a constant-length R8 Mini560 lead B reserve and shorter escort stations."""
from math import acos, asin, cos, degrees, dist, hypot, pi, radians, sin
from pathlib import Path
import sys

from exact_left import Part, V, bounds, check, localize, moved
from exact_mini import StageGeometry, bound_gap, path_check, toolkit
from native_geometry import GROUP
from integrate import MINI, OUT, WORK, digest, doc, read, write

sys.path.insert(0,str(OUT/"solidcraft-220-v2-moving-harness"))
from route_geometry import add, dot, length, scale, sub, support_bound, unit

EXTRA, RADIUS, PAD = 6., 8., 1.85
RESERVE_DIRECTIONS = ((0.,1.,0.),(0.,-1.,0.),(-1.,0.,0.),(1.,0.,0.))
STATIONS = ((0.,0.,6.),(0.,2.2,6.),(0.,2.2,10.),
            (0.,14.2,10.),(0.,26.2,10.),(0.,38.2,10.),(0.,50.2,10.))


def route_solid(segment):
    if segment[0]=="line":
        _,a,b,d=segment
        return Part.makeCylinder(PAD,d,V(*a),V(*unit(sub(b,a))))
    _,center,radial,tangent,angle,radius = segment
    a=add(center,scale(radial,radius))
    ax=V(*radial).cross(V(*tangent))
    edge=Part.makeCircle(PAD,V(*a),V(*tangent))
    face=Part.Face(Part.Wire([edge]))
    return face.revolve(V(*center),ax,degrees(angle))


def stow(source):
    pos=tuple(source["base"])
    base=pos
    axis=tuple(source["axis"])
    assert axis==(0.,0.,1.)
    long=float(source["height"])
    a,b=0.,asin(min(1., long/(4*RADIUS)))
    assert 4*RADIUS*(b-sin(b))>EXTRA
    for _ in range(60):
        m=(a+b)/2
        if 4*RADIUS*(m-sin(m))<EXTRA:
            a=m
        else:
            b=m
    angle=(a+b)/2
    straight=(long-4*RADIUS*sin(angle))/2
    tangent=0.
    segments=[]
    for i,direction in enumerate((-1,1,1,-1)):
        if i in (0,):
            end=add(pos,(0,0,straight))
            segments.append(("line",pos,end,straight))
            pos=end
        u=(0.,sin(tangent),cos(tangent))
        v=(0.,cos(tangent)*direction,-sin(tangent)*direction)
        center=add(pos,scale(v,RADIUS))
        segments.append(("arc",center,scale(v,-1),u,angle,RADIUS))
        tangent+=direction*angle
        pos=add(center,(0.,-RADIUS*cos(tangent)*direction,RADIUS*sin(tangent)*direction))
    end=add(pos,(0,0,straight))
    segments.append(("line",pos,end,straight))
    assert dist(end,add(base,(0,0,long)))<1e-8 and abs(tangent)<1e-10
    assert abs(length(segments)-long-EXTRA)<1e-8
    # Turn the four-arc excursion inboard about the unchanged vertical
    # section axis. This stays outside the actual WS moving envelope.
    def turn(vector):
        return (-vector[1],vector[0],vector[2])
    def place(point):
        return add(base,turn(sub(point,base)))
    rotated=[]
    for kind,*row in segments:
        if kind=="line":
            a,b,d=row
            rotated.append((kind,place(a),place(b),d))
        else:
            center,radial,tangent,sweep,radius=row
            rotated.append((kind,place(center),turn(radial),turn(tangent),sweep,radius))
    return rotated,angle


def prefix_sections(features, lane):
    result={}
    total=0.
    for i in range(1,16):
        f=features[f"Converter {lane} section {i:02}"]
        if f["type"]=="cylinder":
            result[i]=(tuple(f["base"]),tuple(f["axis"]),total)
            total+=float(f["height"])
        else:
            total+=abs(radians(float(f["angle"].replace("(","").replace(")",""))))*RADIUS
    return result


def arc_from_tangents(point, tangent, direction):
    cosine=max(-1.,min(1.,dot(tangent,direction)))
    angle=acos(cosine)
    if angle<1e-9:
        return None,point
    side=unit(sub(direction,scale(tangent,cosine)))
    center=add(point,scale(side,RADIUS))
    end=add(point,add(scale(tangent,RADIUS*sin(angle)),scale(side,RADIUS*(1-cosine))))
    return ("arc",center,scale(side,-1.),tangent,angle,RADIUS),end


def excess_angle(extra):
    lo,hi=0.,pi/2
    assert extra<4*RADIUS*(hi-sin(hi))
    for _ in range(55):
        m=(lo+hi)/2
        if 4*RADIUS*(m-sin(m))<extra:
            lo=m
        else:
            hi=m
    return (lo+hi)/2


def constant_length_route(start, tangent, target, required, preference):
    end_tangent=(1.,0.,0.)
    u=unit(sub(target,start))
    for _ in range(55):
        initial,p=arc_from_tangents(start,tangent,u)
        final,delta=arc_from_tangents((0.,0.,0.),u,end_tangent)
        q=sub(target,delta)
        u=unit(sub(q,p))
    assert dist(add(p,scale(u,dist(q,p))),q)<1e-8
    unlooped=length([arc for arc in (initial,final) if arc is not None])+dist(q,p)
    spare=required-unlooped
    if spare<=0.:
        return unlooped,None
    psi=excess_angle(spare/3)
    excursion=unit(sub(preference,scale(u,dot(preference,u))))
    straight=(dist(q,p)-12*RADIUS*sin(psi))/4
    if straight<=.005:
        return unlooped,None
    sections=[initial] if initial is not None else []
    cursor=p
    for i in range(4):
        after=add(cursor,scale(u,straight))
        sections.append(("line",cursor,after,straight))
        cursor=after
        if i==3:
            break
        def tangent_at(a):
            return add(scale(u,cos(a)),scale(excursion,sin(a)))
        offsets=(0.,psi,0.,-psi,0.)
        for a,b in zip(offsets,offsets[1:]):
            arc,cursor=arc_from_tangents(cursor,tangent_at(a),tangent_at(b))
            sections.append(arc)
    assert dist(cursor,q)<1e-8
    if final is not None:
        _,ctr,*geometry=final
        sections.append(("arc",add(ctr,q),*geometry))
    assert abs(length(sections)-required)<1e-7
    return unlooped,sections


def trial(source, stow_path, output):
    fixture=read(stow_path)
    assert fixture["archive_sha256"]==digest(source)
    root=StageGeometry(source)
    features={r["name"]:r for r in doc(source)["features"]}
    routes=read(MINI/"continuous-replay.json")["wire_route"]
    route=routes["B"]
    stowed, angle=stow(features["Converter B section 09"])
    padded=[route_solid(row) for row in stowed]
    assert all(s.isValid() and len(s.Solids)==1 for s in padded)
    cover=tuple(fixture["installed_stow_XYZ_cover"]["bbox"][k] for k in ("min","max"))
    assert min(min(v-u,x-y) for s in padded for u,v,y,x in zip(cover[0],bounds(s)[0],bounds(s)[1],cover[1],strict=True))>=0.
    assert max(hypot(max(abs(a[1]),abs(b[1])),max(abs(a[2]),abs(b[2]))) for a,b in map(bounds,padded)) <fixture["shell_roll_cover_radius_mm"]
    mats={}
    for name in fixture["fixed_local_peers"]:
        peer=Part.read(str(WORK/"reserve"/f"{name}.step"))
        mates=[check(s,peer) for s in padded]
        assert all(w.get("overlap_mm3",0)<2e-7 for w in mates), (name,mates)
        mats[name]=mates
    total=route["nominal_male_to_pad_mm"]+EXTRA
    flexible=total-route["formed_unjacketed_end_mm"]
    data={
        "source_sha256":digest(source),
        "B_total_centerline_mm":total,"B_flexible_centerline_mm":flexible,
        "B_additional_installed_reserve_mm":EXTRA,"radius_mm":RADIUS,
        "B09_replacement_segments":stowed,"stow_arc_angle_deg":degrees(angle),
        "stow_axis_shift_X_mm":2*RADIUS*(1-cos(angle)),
        "stow_fixed_peer_checks":mats,"stow_original_endpoints_and_tangents_retained":True,
        "native_stow_readback_sha256":digest(stow_path),"stow_shell_cover_pass":True,
        "full_signed_WS_stow_clearance_lower_mm":fixture["WS_swept_separation_lower_mm"],
        "bounded_G_escorts":[],
        "retained_prefix_scope":"Every bound generously puts all 6 mm of extra stock downstream of the held tangent.",
    }
    Part.makeCompound(padded).exportBrep(str(WORK/"reserve"/"Mini560-B-R8-StowTrial.brep"))
    write(output,data)
    sections=prefix_sections(features,"B")
    a_start,a_tangent,a_spent=prefix_sections(features,"A")[3]
    a_available=routes["A"]["nominal_male_to_pad_mm"]-routes["A"]["formed_unjacketed_end_mm"]-a_spent
    for pose in STATIONS:
        target=add(tuple(route["jacket_exit_mm"]),pose)
        row={"tray_xyz_mm":pose,"retained_upstream_endpoint_budgets":{}}
        for section in (15,13,11,9,7,5,3,1):
            start,tangent,spent=sections[section]
            result={"stock_prefix_mm":spent,"remaining_mm":flexible-spent,"chord_mm":dist(start,target)}
            if section <= 9:
                result.update(support_bound(start,target,tangent,(1.,0.,0.),
                                            start_runoff=0.,finish_runoff=0.,radius=RADIUS))
            floor=result.get("lower_mm",result["chord_mm"])
            result["signed_shortfall_mm"]=floor-result["remaining_mm"]
            row["retained_upstream_endpoint_budgets"][str(section)]=result
        start,tangent,spent=sections[3]
        route_options=[constant_length_route(start,tangent,target,flexible-spent,axis)
                       for axis in RESERVE_DIRECTIONS]
        proposals=[recipe for _,recipe in route_options if recipe is not None]
        row["B03_bounded_constant_length_solutions"]=len(proposals)
        row["B03_unlooped_two_arc_path_length_mm"]=route_options[0][0]
        if proposals:
            # Select the first direction, toward the open positive-Y side,
            # for exact placed-shape checks at each station.
            recipe=proposals[0]
            solids=[route_solid(segment) for segment in recipe]
            assert all(s.isValid() for s in solids)
            row["free_span_length_mm"]=length(recipe)
            row["section_recipe"]=recipe
            solid=Part.makeCompound(solids)
            new_obstructions={}
            unknown=[]
            for n,view in root.state.items():
                if n=="NominalShellEnvelope" or n.startswith("Converter B section "):
                    continue
                if n.startswith("Mini560 B "):
                    continue
                if n.startswith(("Stepdown","Mini560 ")):
                    continue
                limits=tuple(view["bbox"][tag] for tag in ("min","max"))
                if bound_gap(bounds(solid),limits)>.003:
                    continue
                if n not in root.transfers["names"]:
                    unknown.append(n)
                    continue
                peer=root.shape(n)
                for i,s in enumerate(solids):
                    local=localize(peer,bounds(s),pad=.02)
                    if local.Solids:
                        r=check(s,local)
                        if r.get("overlap_mm3",0)>2e-7:
                            new_obstructions[f"{i+1} | {n}"]=r
            # Keeper, tray and component envelope move with the board. The
            # flexible jacket terminates before the formed pad exit.
            for name in GROUP:
                peer=moved(root.shape(name),pose)
                for i,s in enumerate(solids):
                    if bound_gap(bounds(s),bounds(peer))>.003:
                        continue
                    r=check(s,peer)
                    if r.get("overlap_mm3",0)>2e-7:
                        new_obstructions[f"{i+1} | {name} (moving)"]=r
            row["solid_obstructions"]=new_obstructions
            row["native_near_peers_outside_exact_transfer"]=unknown
            target_a=add(tuple(routes["A"]["jacket_exit_mm"]),pose)
            unlooped_a,recipe_a=constant_length_route(a_start,a_tangent,target_a,a_available,RESERVE_DIRECTIONS[0])
            row["lane_A_stock_length_study"]={"free_span_available_mm":a_available,"two_arc_length_mm":unlooped_a}
            a_solids=[]
            if recipe_a:
                a_solids=[route_solid(segment) for segment in recipe_a]
                assert all(s.isValid() for s in a_solids)
                row["lane_A_stock_length_study"]["free_span_exact_mm"]=length(recipe_a)
                cross_checks={}
                for i,a in enumerate(a_solids):
                    for j,b in enumerate(solids):
                        if bound_gap(bounds(a),bounds(b))>.003:
                            continue
                        r=check(a,b)
                        if r.get("overlap_mm3",0)>2e-7:
                            cross_checks[f"A{i+1} | B{j+1}"]=r
                row["lane_A_stock_length_study"]["cross_lane_positive_witnesses"]=cross_checks
            if pose==STATIONS[-1]:
                ws_stop={}
                for n,phase,ws_shape,delta in toolkit(root):
                    for lane, pieces in (("A",a_solids),("B",solids)):
                        for i,s in enumerate(pieces):
                            r=path_check(ws_shape,s,delta)
                            if r["status"]!="clear":
                                ws_stop[f"{phase} | {n} | {lane} wire section {i+1}"]=r
                row["Stage_H_wire_stops"]=ws_stop
                solid.exportBrep(str(WORK/"reserve"/"Mini560-B-R8-TerminalTrial.brep"))
        data["bounded_G_escorts"].append(row)
        write(output,data)
    data["disposition"]=("R8 B stow and nominal constant-stock B stations are isolated trials. "
        "A supported guide release and all fixed and moving peers over a continuous two-lead path remain open.")
    write(output,data)


if __name__=="__main__":
    trial(*(Path(s) for s in sys.argv[1:]))
