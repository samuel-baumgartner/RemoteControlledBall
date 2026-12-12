"""Check continuously corrected R8 routes with conservative solid drifts."""
from collections import Counter
from math import dist, hypot
from pathlib import Path
import sys

from lane_family import Lane, R, geometry_rows, np
from intervals import Interval, Jet
from scipy.optimize import brentq
from lane_exact import (FIXED, JACKETS, OMIT, PACKET, EPS, StageGeometry, make_lanes,
                        bound_gap, moved, volume, bounds, FRAME, localize, toolkit)
from exact_mini import path_check
from integrate import digest, read, write

ADJUST = {"A":11,"B":14}
PAD = 1.85
TOL = .001


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def add(a,b):
    return tuple(x+y for x,y in zip(a,b,strict=True))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def scale(v,s):
    return tuple(x*s for x in v)


def norm(v):
    return sum(x.sqr() for x in v).sqrt()


def unit(v):
    return scale(v,Jet(1)/norm(v))


def linear(a,b,t):
    # Evaluate interpolation as a + t*(b-a), with exact endpoints.
    return Jet(a)+Jet(t,1.)*(Jet(b)-a)


def tangent_geometry(lane, c, pose):
    x=(Jet(1.),Jet(0.),Jet(0.))
    start=tuple(Jet(q) for q in lane.start)
    initial=tuple(Jet(q) for q in lane.tangent)
    seam=add(tuple(Jet(q) for q in lane.seam),pose)
    p=[start,add(start,scale(initial,c[0])),
       *(tuple(c[i:i+3]) for i in range(1,len(c)-2,3)),
       sub(seam,scale(x,c[-2])),seam]
    vec=[sub(b,a) for a,b in zip(p,p[1:])]
    lengths=[norm(v) for v in vec]
    u=[scale(v,Jet(1.)/length) for v,length in zip(vec,lengths,strict=True)]
    # These two edge directions do not depend on the adjustable run lengths.
    u[0]=initial
    u[-1]=x
    theta=[dot(a,b).acos() for a,b in zip(u,u[1:])]
    trim=[R*(t*.5).tan() for t in theta]
    length=sum(lengths)+sum(R*t-2*c for t,c in zip(theta,trim,strict=True))+4*R*(c[-1]-c[-1].sin())
    return length,p,u,theta,trim


def correction(lane, a, b, p0, p1, lo, hi):
    index=ADJUST[lane.name]
    t=Interval(lo,hi)
    mid=(lo+hi)*.5
    controls=[linear(x,y,t) for x,y in zip(a,b,strict=True)]
    pose=[linear(x,y,t) for x,y in zip(p0,p1,strict=True)]
    point=(1-mid)*a+mid*b
    xyz=(1-mid)*p0+mid*p1

    def residual(value):
        trial=point.copy()
        trial[index]+=value
        return lane.measure(trial,xyz)[0]-lane.budget

    # Establish one unique zero in the same correction strip for every t.
    rd=tangent_geometry(lane,controls,pose)[0].d.size()
    off=max(1e-6,2*(abs(residual(0.))+rd*(hi-lo)*.5+1e-10))
    for _ in range(5):
        strip=[Jet(x.v,i==index) for i,x in enumerate(controls)]
        strip[index]=Jet(strip[index].v+Interval(-off,off),1.)
        slope=tangent_geometry(lane,strip,[Jet(x.v) for x in pose])[0].d
        slope_min=min(abs(slope.lo),abs(slope.hi))
        if slope.lo*slope.hi<=0:
            raise ValueError("correction branch is not monotone at this width")
        need=(abs(residual(0.))+rd*(hi-lo)*.5+1e-9)/slope_min
        if off>need:
            break
        off=need*1.02
    else:
        raise ValueError("no enclosed length root")
    u=brentq(residual,-off,off,xtol=8e-14)
    point[index]+=u
    controls[index]=Jet(controls[index].v+Interval(-need,need))
    return point,xyz,controls,pose,need


def arc_interval(p,u,v,theta):
    side=unit(sub(v,scale(u,dot(u,v))))
    return "arc",add(p,scale(side,R)),scale(side,-1),u,theta


def reserve_intervals(a,b,u,eta):
    x=(Jet(1.),Jet(0.),Jet(0.))
    e=unit(sub(x,scale(u,u[0])))
    lead=(norm(sub(b,a))-4*R*eta.sin())*.5
    if lead.v.lo<=0:
        raise ValueError("reserve tangent run reaches zero")
    p=add(a,scale(u,lead))
    out=[("line",a,p,u)]
    for i,start in enumerate((Jet(0.),eta,Jet(0.),-eta)):
        d0=add(scale(u,start.cos()),scale(e,start.sin()))
        turn=-1 if i in (1,2) else 1
        side=scale(sub(scale(e,start.cos()),scale(u,start.sin())),turn)
        out.append(("arc",add(p,scale(side,R)),scale(side,-1),d0,eta))
        p=add(p,scale(add(scale(d0,eta.sin()),scale(side,1-eta.cos())),R))
    out.append(("line",p,b,u))
    return out


def differences(lane, controls, pose, recipe):
    _,p,u,theta,trim=tangent_geometry(lane,controls,pose)
    components=[]
    for i,v in enumerate(u):
        a=add(p[i],scale(v,trim[i-1])) if i else p[i]
        b=sub(p[i+1],scale(v,trim[i])) if i<len(trim) else p[i+1]
        # Positive untrimmed run proves that the adjacent R8 fillets do not
        # reverse or overlap their prescribed tangency order.
        if dot(sub(b,a),v).v.lo<=0:
            raise ValueError("tangency order cannot be bounded")
        if lane.uses_reserve and i==3:
            components.extend(reserve_intervals(a,b,v,controls[-1]))
        else:
            components.append(("line",a,b,v))
        if i<len(theta):
            components.append(arc_interval(b,v,u[i+1],theta[i]))
    result=[]
    for enclosed, actual in zip(components,recipe,strict=True):
        assert enclosed[0]==actual[0]
        def deviation(ranged,center):
            return hypot(*( (v.v-c).size() for v,c in zip(ranged,center,strict=True)))
        if actual[0]=="line":
            _,a,b,d=actual
            direction=scale(sub(b,a),1./d)
            result.append(max(deviation(enclosed[1],a),deviation(enclosed[2],b))+
                          PAD*deviation(enclosed[3],direction)+1e-7)
        else:
            _,c,r,t,angle,_=actual
            center=deviation(enclosed[1],c)
            radial=deviation(enclosed[2],r)
            tangent=deviation(enclosed[3],t)
            angular=(enclosed[4].v-angle).size()
            # Match angle fractions and corresponding points of each jacket
            # cross section. The binormal variation is bounded by dr + dt.
            result.append(center+(R+2*PAD)*(radial+tangent)+
                          (R+PAD)*angular+1e-7)
    return result


def bounds_gap(a,b):
    return bound_gap(bounds(a),bounds(b))


def recipe_drift(a,b):
    if a is None:
        return 0.
    if a[0]=="translation":
        return dist(a[1],b[1])
    if a[0]=="line":
        oa,ob,ol=a[1:]
        na,nb,nl=b[1:]
        od=scale(sub(ob,oa),1./ol)
        nd=scale(sub(nb,na),1./nl)
        return max(dist(oa,na),dist(ob,nb))+PAD*dist(od,nd)+1e-8
    _,oc,orr,ot,oa,_=a
    _,nc,nr,nt,na,_=b
    return dist(oc,nc)+(R+2*PAD)*(dist(orr,nr)+dist(ot,nt))+(R+PAD)*abs(oa-na)+1e-8


class Clearance:
    def __init__(self,geo):
        self.geo=geo
        self.distances={}
        self.fixed={}
        for name in geo.transfers["names"]:
            if name in OMIT or name in PACKET or name.startswith("Converter ") and name not in FIXED:
                continue
            self.fixed[name]=geo.shape(name)
        # Entire candidate-wire corridor with guard. This crop follows only
        # static frame material. Bounding checks reject any station beyond it.
        self.crop=((-65.,29.,-71.),(-14.,78.,54.))
        self.fixed[FRAME]=localize(geo.shape(FRAME),self.crop,pad=0.)
        self.boxes={k:bounds(v) for k,v in self.fixed.items()}
        self.near_unknown={n:tuple(r["bbox"][k] for k in ("min","max")) for n,r in geo.state.items()
                           if n not in self.fixed and n not in OMIT and n not in PACKET and not n.startswith("Converter ")}

    def interval(self,station,drifts,pose_drift):
        geo=self.geo
        moved_packet={n:moved(geo.shape(n),station["translation_mm"]) for n in PACKET}
        lanes=make_lanes(geo,station)
        a,b=(f+j for f,j in lanes.values())
        da,db=(drifts[n]+[pose_drift]*5 for n in "AB")
        sa,sb=([bounds(s) for s in g] for g in (a,b))
        translated=("translation",tuple(station["translation_mm"]))
        ea,eb=(station["lanes"][n]["recipe"]+[translated]*5 for n in "AB")
        mp_boxes={name:bounds(s) for name,s in moved_packet.items()}
        floor=float("inf")
        near=0

        def pair(s,p,box_s,box_p,d,e,name,x,y):
            nonlocal floor,near
            lower=bound_gap(box_s,box_p)-d-e-TOL
            if lower <= 0:
                if name in self.distances:
                    gap,old_x,old_y=self.distances[name]
                    lower=gap-recipe_drift(x,old_x)-recipe_drift(y,old_y)-d-e-TOL
                if lower<=0:
                    near += 1
                    gap=s.distToShape(p)[0]
                    self.distances[name]=gap,x,y
                    lower=gap-d-e-TOL
                    if lower<=0:
                        return [name,gap,d+e]
            floor=min(floor,lower)
            return None

        for i,s in enumerate(a):
            for j,p in enumerate(b):
                stop=pair(s,p,sa[i],sb[j],da[i],db[j],f"A{i+1} | B{j+1}",ea[i],eb[j])
                if stop:
                    return None,near,stop
        for lane,shapes,boxes,ds,ep in (("A",a,sa,da,ea),("B",b,sb,db,eb)):
            for i,(s,bb,d) in enumerate(zip(shapes,boxes,ds,strict=True)):
                for name,unknown in self.near_unknown.items():
                    if bound_gap(bb,unknown)<=d+TOL:
                        return None,near,[f"{lane}{i+1} | {name}",None,d]
                if any(lo+c+TOL>=x or hi-c-TOL<=y for lo,hi,x,y,c in
                       zip(*self.crop,*bb,(d,)*3,strict=True)):
                    raise ValueError("candidate left the exact frame crop")
                for name,p in self.fixed.items():
                    if i==0 and name==f"Converter {lane} section 02":
                        continue
                    stop=pair(s,p,bb,self.boxes[name],d,0.,f"{lane}{i+1} | {name}",ep[i],None)
                    if stop:
                        return None,near,stop
                for name,p in moved_packet.items():
                    if i==len(shapes)-1 and name==f"Mini560 {lane} pad exit 01":
                        continue
                    stop=pair(s,p,bb,mp_boxes[name],d,pose_drift,f"{lane}{i+1} | {name}",ep[i],translated)
                    if stop:
                        return None,near,stop
                # Adjacent sections have a shared normal cap by construction.
                # Every nonadjacent pair is checked under the same drift bound.
                for j in range(i+2,len(shapes)):
                    stop=pair(s,shapes[j],bb,boxes[j],d,ds[j],f"{lane}{i+1} | {lane}{j+1}",ep[i],ep[j])
                    if stop:
                        return None,near,stop
        return floor,near,None


def main(model, seed, output):
    g=StageGeometry(model)
    clearance=Clearance(g)
    lanes={n:Lane(model,n,row) for n,row in geometry_rows(model)}
    knots=read(seed)
    r={"archive_sha256":digest(model),"coverage":[],
       "method":"For each cell, bound the unique length root by interval derivatives and its solid Hausdorff drift by interval frame coordinates. Exact midpoint distances minus both drifts and 0.001 mm kernel guard bound separation.",
       "guard_mm":TOL,"closed_exact_length_mm":{n:k.budget for n,k in lanes.items()},
       "same_curve_forward_and_return":True,"full_motion_certified":False}
    for k,(a,b) in enumerate(zip(knots,knots[1:])):
        # Reset anchors and make receipt comparisons independent of preceding legs.
        clearance.distances.clear()
        p0,p1=(np.array(w["translation_mm"]) for w in (a,b))
        c0={n:np.array(a["lanes"][n]["controls"]) for n in lanes}
        c1={n:np.array(b["lanes"][n]["controls"]) for n in lanes}
        pending=[(0.,1.)]
        chain=[]
        limits=Counter()
        while pending:
            lo,hi=pending.pop()
            drift={}
            station={"translation_mm":(p0+(lo+hi)*.5*(p1-p0)).tolist(),"lanes":{}}
            pose_drift=dist(p0,p1)*(hi-lo)*.5
            try:
                for n,lane in lanes.items():
                    x,p,c,pose,rad=correction(lane,c0[n],c1[n],p0,p1,lo,hi)
                    recipe=lane.recipe(x,p)
                    drift[n]=differences(lane,c,pose,recipe)
                    station["lanes"][n]={"recipe":recipe}
                floor,near,stop=clearance.interval(station,drift,pose_drift)
            except ValueError as exc:
                floor,near,stop=None,0,[str(exc),None,None]
            if floor is not None:
                chain.append({"fraction":[lo,hi],"lower_mm":floor,"exact_near_checks":near})
                continue
            limits[stop[0]]+=1
            if hi-lo<=1/256:
                chain.append({"fraction":[lo,hi],"unresolved":stop})
                # A cell with a persistent zero-distance obstruction cannot
                # certify the chain. Keep its exact diagnostic and continue.
                if len([x for x in chain if "unresolved" in x])>=4:
                    break
                continue
            mid=(lo+hi)*.5
            pending.extend(((mid,hi),(lo,mid)))
        if not pending:
            assert chain[0]["fraction"][0]==0 and chain[-1]["fraction"][1]==1
            assert all(x["fraction"][1]==y["fraction"][0] for x,y in zip(chain,chain[1:]))
        row={"from_mm":p0.tolist(),"to_mm":p1.tolist(),"intervals":chain,
             "subdivision_reasons":dict(limits),"unexamined_cells":len(pending)}
        r["coverage"].append(row)
        write(output,r)
        print("continuous",k+1,len(chain),len(pending),dict(limits),flush=True)
    r["full_motion_certified"]=all(not x["unexamined_cells"] and
                                   all("lower_mm" in y for y in x["intervals"]) for x in r["coverage"])
    write(output,r)


if __name__=="__main__":
    main(*(Path(p) for p in sys.argv[1:]))
