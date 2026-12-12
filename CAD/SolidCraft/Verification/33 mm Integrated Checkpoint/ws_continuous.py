"""Bound the endpoint switch contact analytically and certify the remaining arcs."""
from math import cos, hypot, pi, radians, sin
from pathlib import Path
import sys

from focused_occt import Operands, Part, V, bounds, moved, volume
from integrate import digest, write

SWITCHES = (("SwitchPlunger","InstalledPiece221","InstalledPiece222",-1),
            ("SwitchPlunger001","InstalledPiece215","InstalledPiece223",1))
STROKE=.39
LEAD=.5262222222222222
CRADLE="InstalledPiece327"
GUARD=.000015


def calculate(model,destination):
    geom=Operands(model)
    cradle=geom[CRADLE]
    assert cradle.isValid() and cradle.isClosed()
    result={"archive_sha256":digest(model),"continuous":{}}
    for p,h,k,sign in SWITCHES:
        plunger,housing,keeper=[geom[n] for n in (p,h,k)]
        end=moved(cradle,(0,0,0),sign*90.)
        (xmin,ymin,zmin),(xmax,ymax,zmax)=bounds(plunger)
        # At the active endpoint take u=-sign*x, orienting both mirrored
        # sides toward +u. The entire candidate plunger volume for the
        # final 1.5 degrees is inside the endpoint-frame clipping box.
        assert abs(zmin-23.56)<1.e-6
        assert min(abs(xmin),abs(xmax))>31.34999
        radial=hypot(max(abs(xmin),abs(xmax)),zmax+STROKE)
        pad=2.*radial*sin(radians(1.5)/2)+.005
        clip=Part.makeBox(xmax-xmin+2*pad,ymax-ymin+.01,zmax-zmin+STROKE+2*pad,
                         V(xmin-pad,ymin-.005,zmin-pad))
        local=end.common(clip)
        assert local.isValid() and len(local.Solids)>0,(p,local.isValid(),len(local.Solids))
        ql,qh=bounds(local)
        assert abs(qh[2]-23.95)<1.e-6,(p,qh)
        # Volume and maximal plane are exact within the declared kernel
        # tolerance, rather than a distance-only inference at one pose.
        above=Part.makeBox(xmax-xmin+2*pad,ymax-ymin+.01,4.,
                           V(xmin-pad,ymin-.005,23.95))
        above_volume=volume(local.common(above))
        assert above_volume<2.e-8
        # world z <= (23.95-u*sin(epsilon))/cos(epsilon) for each
        # possible contact point, with u >= 31.34999. Its fall per degree
        # is bounded below by the following constant before the lead-in ends.
        slope=(31.34999-23.95*sin(radians(1.5)))*pi/180
        assert slope>LEAD
        rows={"cradle_endpoint_contact_zone":{"epsilon_deg":[0.,1.5],"window_xyz_bounds_mm":bounds(clip),
                "endpoint_section_zmax_mm":qh[2],"common_above_endpoint_plane_mm3":above_volume,
                "separation_rate_floor_mm_per_degree":slope,
                "lead_in_rate_mm_per_degree":LEAD,"guard_status":"nominal endpoint contact with 1e-6 coordinate tolerance"},
              "continuous_cells":{}}
        result["continuous"][p]=rows
        write(destination,result)

        # Every pose outside the near-end contact zone is certified by
        # exact midpoint distance minus maximal rigid chord. Moving
        # plunge strokes use the small Y slab occupied by the switch.
        switch_window=Part.makeBox(150.,ymax-ymin+.02,150.,V(-75.,ymin-.01,-75.))
        swept_local=cradle.common(switch_window)
        assert swept_local.isValid() and len(swept_local.Solids)>0
        md=rows["continuous_cells"]
        w0,w1=bounds(swept_local)
        cc_radius=hypot(max(abs(w0[0]),abs(w1[0])),max(abs(w0[2]),abs(w1[2])))
        # Cradle material outside the slice has at least 0.01 mm axial
        # separation, because its rotation leaves world Y invariant.
        for name,peer in ((p,plunger),(h,housing),(k,keeper)):
            if name==p:
                lo,hi=(-88.5,90.) if sign<0 else (-90.,88.5)
                target,radius=swept_local,cc_radius
            else:
                lo,hi=-90.,90.
                target=cradle
                l0,l1=bounds(target)
                radius=hypot(max(abs(l0[0]),abs(l1[0])),max(abs(l0[2]),abs(l1[2])))
            q=[(lo,hi)]
            passes=[]
            pending=[]
            while q:
                a,b=q.pop()
                mid=(a+b)/2
                placed=moved(target,(0,0,0),mid)
                distance=placed.distToShape(peer)[0]
                lower=distance-2*radius*sin(radians(b-a)/4)-GUARD
                if lower>0:
                    passes.append([a,b,min(lower,.01) if name==p else lower])
                elif b-a<.002:
                    pending.append([a,b,distance])
                else:
                    q += [(mid,b),(a,mid)]
            md["cradle vs "+name]={"certified":sorted(passes),"unresolved":sorted(pending),
                                   "checked_angle_domain_deg":[lo,hi],"radius_bound_mm":radius}
            write(destination,result)
        # Plunger against its own housing and back keeper through full
        # 0–0.39 mm travel. Any persistent modeled contact is named.
        for n,peer in ((h,housing),(k,keeper)):
            q=[(0.,.39)]
            samples=[]
            pending=[]
            while q:
                a,b=q.pop()
                m=(a+b)/2
                mbody=moved(plunger,(0,0,m))
                dst=mbody.distToShape(peer)[0]
                lower=dst-(b-a)/2-GUARD
                if lower>0:
                    samples.append([a,b,lower])
                elif b-a<.004:
                    pending.append([a,b,dst,volume(mbody.common(peer))])
                else:
                    q += [(m,b),(a,m)]
            md[p+" vs "+n]={"certified":sorted(samples),"unresolved":sorted(pending)}
            write(destination,result)


if __name__=="__main__":
    calculate(*(Path(s) for s in sys.argv[1:]))
