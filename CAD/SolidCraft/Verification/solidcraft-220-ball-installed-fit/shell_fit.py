"""Certify exact full X-roll separation using meridional containment."""
from functools import lru_cache
from math import cos, hypot, isfinite, pi, sqrt
import sys

from current import CONTROLS, GUARD, MODEL, SHELLS, WORK, digest, law, mode_doc, read, reduced, write
from geometry_check import Part, V, bounds, box, common, compact_exact, shape
from shell import radius

GUARD_TOTAL = 2*GUARD
AX = V(1,0,0)


@lru_cache
def face_index(tag,name):
    s=shape(tag,name)
    return tuple((f,bounds(f),f.Surface) for f in s.Faces)


@lru_cache
def shell_radius(tag,n,xlo,xhi):
    s=shape(tag,n)
    xlo,xhi=xlo-GUARD_TOTAL,xhi+GUARD_TOTAL
    extent=bounds(s)
    if xhi<extent[0][0] or xlo>extent[1][0]:
        return None
    if s.isInside(V((xlo+xhi)/2,0,0),1e-7,True):
        return 0.
    axis=Part.makeLine(V(xlo,0,0),V(xhi,0,0))
    lower=float("inf")
    for f,bb,surface in face_index(tag,n):
        lo,hi=max(bb[0][0]-GUARD,xlo),min(bb[1][0]+GUARD,xhi)
        if lo>hi:
            continue
        floor=radius(0,bb)[0]
        if isinstance(surface,Part.Sphere):
            c=surface.Center
            dx=max(abs(lo-c.x),abs(hi-c.x))
            r=sqrt(max(0.,surface.Radius**2-dx**2))
            floor=max(floor,r-hypot(c.y,c.z))
        elif isinstance(surface,Part.Cylinder) and abs(surface.Axis.x)>1.-1e-12:
            c=surface.Center
            floor=max(floor,surface.Radius-hypot(c.y,c.z))
        if floor<lower:
            floor=max(floor,f.distToShape(axis)[0])
            lower=min(lower,floor)
    return lower if isfinite(lower) else None


def radial_upper(peer):
    bb=bounds(peer)
    # For a 16-direction regular circumscribed polygon, one normal lies
    # within pi/16 of any radius direction. Kernel opt bounds are unmeshed.
    exact=[]
    for angle in range(0,360,45):
        q=peer.copy()
        q.rotate(V(0,0,0),AX,angle/2)
        lo,hi=bounds(q)
        exact.extend((abs(lo[1]),abs(lo[2]),abs(hi[1]),abs(hi[2])))
    return min(radius(0,bb)[1],max(exact)/cos(pi/16))


def inside_slice(tag,n,peer,xlo,xhi,depth,max_depth):
    inner=shell_radius(tag,n,xlo,xhi)
    if inner is None:
        return [{"x_mm":[xlo,xhi],"kind":"axial_separation"}], []
    peer_r=radial_upper(peer)
    margin=inner-peer_r-GUARD_TOTAL
    if margin>0:
        return [{"x_mm":[xlo,xhi],"kind":"meridian_clear","shell_inner_mm":inner,
                 "peer_radius_upper_mm":peer_r,"radial_floor_mm":margin}], []
    # The exact complement witnesses any material outside the certified
    # inner cylinder. We carry partial partitions if that material exists.
    available=inner-GUARD_TOTAL
    if available>0 and margin > -4.:
        cylinder=Part.makeCylinder(available,xhi-xlo+1.,V(xlo-.5,0,0),AX)
        cut=peer.cut(cylinder)
        assert cut.isNull() or cut.isValid()
        if not cut.Solids and not cut.Faces:
            return [{"x_mm":[xlo,xhi],"kind":"exact_inner_cylinder_containment",
                     "shell_inner_mm":inner,"peer_contained_radius_mm":available,
                     "radial_guard_mm":GUARD_TOTAL}], []
    if depth==max_depth or xhi-xlo<.3:
        return [], [{"x_mm":[xlo,xhi],"shell_inner_mm":inner,"peer_radius_upper_mm":peer_r}]
    mid=(xlo+xhi)/2
    lo,hi=bounds(peer)
    result=[]
    pending=[]
    for a,b in ((xlo,mid),(mid,xhi)):
        window=box((a,lo[1]-.1,lo[2]-.1),(b,hi[1]+.1,hi[2]+.1))
        try:
            clipped=common(peer,window)
            if not clipped.Solids:
                result.append({"x_mm":[a,b],"kind":"exact_empty_peer_slab"})
                continue
            assert all(s.isClosed() for s in clipped.Solids)
            p,q=inside_slice(tag,n,clipped,a,b,depth+1,max_depth)
            result.extend(p); pending.extend(q)
        except (RuntimeError,AssertionError,Part.OCCError) as e:
            pending.append({"x_mm":[a,b],"reason":str(e)})
    return result,pending


def audit(tag,rows,folder):
    output=[]
    d=mode_doc()
    drives,_,_=law(d)
    for row in rows:
        a,b=row["pair"]
        shell=next(n for n in (a,b) if n in SHELLS)
        peer=b if shell==a else a
        ms,mp=reduced(drives.get(shell,()),drives.get(peer,()))
        fn=WORK/f"{tag}-exact.json"
        result={"pair":row["pair"],"pair_id":row["pair_id"],"shell":shell,
                "relative_domain_ShellRoll_deg":[0,360]}
        try:
            assert len(ms)==1 and not mp and ms[0][1]==(0.,0.,0.) and ms[0][2]==(1.,0.,0.)
            assert [str(v) for v in ms[0][3]]==["1",*["0"]*(len(CONTROLS)-1)]
            operand=shape(tag,peer)
            l,h=(r[0] for r in bounds(operand))
            accepted,pending=inside_slice(tag,shell,operand,l,h,0,4 if peer.endswith("Frame") else 3)
            result.update(accepted=accepted,unresolved=pending,
                          kind="continuous_shell_clear" if not pending else "open_shell")
            if pending and peer not in {"ConnectedTrialFrame","AxialRightBayFrame"}:
                for angle in (0.,90.,180.,270.):
                    s=shape(tag,shell).copy()
                    s.rotate(V(0,0,0),AX,angle)
                    witness,c=compact_exact(s,operand)
                    if c is not None:
                        fname=f"shell-{row['pair_id'].replace(':','-')}-common.brep"
                        c.exportBrep(str(folder/fname))
                        result.update(kind="moving_positive_overlap",controls_deg={"ShellRoll":angle},
                                      witness=witness,geometry=fname)
                        break
        except (RuntimeError,AssertionError,Part.OCCError,FileNotFoundError) as e:
            result.update(kind="open_shell_kernel",reason=str(e))
        output.append(result)
        write(fn,{"archive_sha256":digest(MODEL),"guard_total_mm":GUARD_TOTAL,"results":output})
        print(row["pair_id"],peer,result["kind"],flush=True)


if __name__=="__main__":
    from pathlib import Path
    tag=sys.argv[1]
    item=next(r for r in read(WORK/"shell-scopes.json")["tasks"] if r["tag"]==tag)
    audit(tag,item["pairs"],Path(sys.argv[2]))
