"""Prototype only: removable hanger gate around the EXISTING 12x6mm tail.
Raw xt60_geom coordinates; caller applies its existing XT60 carrier transform.
Print bottom C face down (world+Z); two exposed upper hooks need local support.
Release two .8mm x7.4mm bottom leaves .3mm outward, slide -Y10mm, then lower.
The keeper must be removed before unplugging either XT60 half.
"""
import math
import FreeCAD as App,Part
V=App.Vector

def box(a,b,c,d,e,f):return Part.makeBox(b-a,d-c,f-e,V(a,c,e))
def prism(points,z0,z1):return Part.Face(Part.makePolygon([V(x,y,z0)for x,y in points]+[V(*points[0],z0)])).extrude(V(0,0,z1-z0))
def dimensions(g,p):
    xm=g['x0']+p.xt60_fit+p.xt60_width/2;ym=g['y0']+p.xt60_fit+p.xt60_thickness/2
    shoulder=g['zf']-6.5;yo=g['y0']-1.5;top=g['zr']+1.5
    return dict(x=xm,y=ym,shoulder=shoulder,z0=shoulder-2.2,z1=shoulder-.2,yo=yo,frame_top=top,
                left=(g['x0']-1.2+.3,g['x0']-1.2+2.3),right=(g['xt']-2.3,g['xt']-.3))
def gate(g,p,release=0.):
    a=dimensions(g,p);x,y,z0,z1=a['x'],a['y'],a['z0'],a['z1'];parts=[]
    left,right=a['left'],a['right']
    parts.append(box(left[0]-.4,right[1]+.1,y-5.2,y-3.2,z0,z1))
    # Bottom leaves grow directly from the flat back bar. Root-fixed quadratic
    # displacement represents clearance, not a measured fatigue/strength result.
    for sign in(-1,1):
        def shift(v):return release*max(0,min(1,(v+3.2)/7.4))**2
        ys=[-3.3+7.5*i/24 for i in range(25)]
        pts=[(x+sign*(6.2+shift(v)),y+v)for v in ys]+[(x+sign*(7.0+shift(v)),y+v)for v in reversed(ys)]
        parts.append(prism(pts,z0,z1))
        pts=[(x+sign*(r+shift(v)),y+v)for r,v in[(5.8,3.2),(5.8,4.2),(7.,4.2),(7.,3.2)]]
        parts.append(prism(pts,z0,z1))
    for index,(xa,xb) in enumerate((left,right)):
        if index==0:xa+=5.;xb+=5.
        parts.extend([box(xa,xb,a['yo']-1.8,y-3.2,z0,z1),
            box(xa,xb,a['yo']-1.8,a['yo']-.2,z0,a['frame_top']+1.6),
            box(xa,xb,a['yo']-.3,a['yo']+1.2,a['frame_top']+.2,a['frame_top']+1.6)])
    out=parts[0]
    for s in parts[1:]:out=out.fuse(s)
    return out
