"""V8-only exposed CNC entry catch, in the board's local coordinates."""
import math
import FreeCAD as App
import ballgen8_screwfree as bg

def slot(p):
 b=bg.board(p,'cnc');u0,u1,v0,v1=bg.ends(b);n0,n1=bg.pcb_n(p,b)
 shape=bg.box(u0-3.8,u0-p.board_fit+1.6,v0-3.2,v0+1.4,n0-14.5,n1+25)
 return bg.placed(shape.mirror(App.Vector(0,(v0+v1)/2,0),App.Vector(0,1,0)),b['th'])

def leaf(p,release=0):
 """Active14.25mm x0.8mm leaf; PETG, external supports in frameX-up print.

 Root remains fixed; the full YZ beam bends quadratically before its barb,
 whose translation then stays constant. This is a connected clearance model,
 not a fatigue or load certification. Release tip1.4mm outward (+localY). The positiveY edge is outside
 the left side-motor insertion column; the old negativeY catch was cut away.
 """
 b=bg.board(p,'cnc');u0,u1,v0,v1=bg.ends(b);n0,n1=bg.pcb_n(p,b);fit=p.pcb_groove_fit
 x0,x1=u0-2.2,u0-p.board_fit;ya,yb=v0-p.board_fit-1.8,v0-p.board_fit-1.
 root=n0-14.5;tip=n0-fit;start=root-1.;end=n1+fit
 def shift(z):return-release*max(0.,min(1.,(z-root)/(tip-root)))**2
 zz=[start+(end-start)*i/50 for i in range(51)]
 body=bg.prism([(ya+shift(z),z)for z in zz]+[(yb+shift(z),z)for z in reversed(zz)],'yz',x0,x1)
 hook=bg.prism([(u0-p.board_fit-1.7,yb-.1-release),(u0-p.board_fit,v0+1.-release),(u0-p.board_fit,yb-.1-release)],'xy',n0-fit,n1+fit)
 anchor=bg.box(x0-.2,x1+.2,ya-.1,v0+.4,root-1.1,root+.1)
 shape=bg.sf_safe_union([anchor,body,hook])
 return bg.placed(shape.mirror(App.Vector(0,(v0+v1)/2,0),App.Vector(0,1,0)),b['th'])
