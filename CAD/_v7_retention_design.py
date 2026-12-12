"""Direct-BREP prototype only; port proven functions into the isolated generator."""
import math
import FreeCAD as App,Part
import ballgen7_screwfree as bg
V=App.Vector
box=bg.box;fuse=bg.fuse;prism=bg.prism

def center(p):return App.Rotation(V(1,0,0),p.main_tilt).multVec(V(0,-p.main_motor_radius,0))

def main_key(p,release=0.):
 c=center(p);x=p.main_motor_front_x+9.3;x1=x+1.8;cy,cz=c.y,c.z
 ring=Part.makeCylinder(10.5,1.8,V(x,cy,cz),V(1,0,0)).cut(Part.makeCylinder(6.9,2.2,V(x-.2,cy,cz),V(1,0,0)))
 ring=ring.cut(box(x-.2,x1+.2,cy-14.,cy,cz-6.9,cz+6.9))
 parts=[ring,box(x,x1,cy+9.,15.2,cz-3.8,cz+3.8),box(x,x1,cy+9.,cy+11.,cz-10.4,cz+10.4),box(x,x1,cy+3.,-7.,cz+9.0,cz+10.4),box(x,x1,cy+3.,13.4,cz-10.4,cz-8.0),box(x,x1,-8.5,-6.5,cz+3.7,cz+10.4),box(x,x1,13.2,15.2,cz-13.6,cz+13.6)]
 # One accessible upper leaf; lower rail is rigid and provides axial guidance.
 #18mm free length,1.4mm thickness,.9mm release gives~0.6% surface strain.
 def dz(y):return -release*max(0.,(y+7.)/14.)**2
 ys=[-7.+17.*i/12 for i in range(13)]
 polygon=[(y,cz+9.0+dz(y)) for y in ys]+[(y,cz+10.4+dz(y)) for y in reversed(ys)]
 parts.append(prism(polygon,'yz',x,x1))
 barb=[(5.2,10.3),(7.5,11.4),(8.,11.4),(8.,10.3)]
 parts.append(prism([(y,cz+z+dz(y)) for y,z in barb],'yz',x,x1))
 return fuse(parts)

def main_slots(p):
 c=center(p);x=p.main_motor_front_x+9.3
 return box(x-.2,x+2.0,-2.,100.,c.z-14.,c.z+14.)

def main_anchors(p):
 c=center(p);x=p.main_motor_front_x+9.3;parts=[]
 for sign in (-1,1):
  za,zb=sorted((c.z+sign*3.,c.z+sign*13.3))
  parts += [box(x-2.8,x-.2,0.,13.,za,zb),box(x+2.,x+4.6,0.,13.,za,zb)]
  if sign>0:
   back=box(x-2.8,x+4.6,0.,13.,c.z+10.7,c.z+13.3)
   back=back.cut(box(x-.25,x+2.05,5.,8.2,c.z+10.6,c.z+14.3))
  else:back=box(x-2.8,x+4.6,0.,13.,c.z-13.3,c.z-10.7)
  parts.append(back)
 return fuse(parts)

def legacy_lid_hooks(p):
 h=bg.arm_hatch_geom(p);xm=(h['x0']+h['x1'])/2;parts=[]
 for sign in (-1,1):
  if sign<0:ya,yb=h['y0']-h['margin'],h['y0']+1.25
  else:ya,yb=h['y1']-1.25,h['y1']+h['margin']
  parts.append(box(xm-4.65,xm+4.65,ya,yb,h['pad0']-1.65,h['pad1']+.001))
 return fuse(parts)

def lid_roots(p):
 h=bg.arm_hatch_geom(p);return (h['x0']+1.6,h['x0']+(h['x1']-h['x0'])/2)

def lid_leaves(p,release=0.):
 h=bg.arm_hatch_geom(p);parts=[]
 for root in lid_roots(p):
  parts.append(box(root-.8,root+.1,h['y0']-2.1,h['y0']-1.3,h['pad0']-2.,h['pad1']+.2))
  parts.append(prism([(root,h['y0']-2.1),(root+12,h['y0']-2.1+release),(root+12,h['y0']-1.3+release),(root,h['y0']-1.3)],'xy',h['pad0']-2.,h['pad1']-.8))
  parts.append(prism([(root+10,h['y0']-3.2+release*10/12),(root+12,h['y0']-3.2+release),(root+12,h['y0']-1.3+release),(root+10,h['y0']-1.3+release*10/12)],'xy',h['pad0']-2.,h['pad0']-.45))
 return fuse(parts)

def _left_positive_edge(p,shape):
 h=bg.arm_hatch_geom(p)
 return bg._mx(shape.mirror(V(0,h['y'],0),V(0,1,0)),-1)

def lid(p,sx,release=0.):
 rigid=bg._arm_lid_base(p,sx).cut(bg._mx(legacy_lid_hooks(p),sx))
 leaves=lid_leaves(p,release)
 if sx<0:leaves=_left_positive_edge(p,leaves)
 return fuse([rigid,bg.side_lid_fork(p,sx),leaves])

def lid_slots(p):
 h=bg.arm_hatch_geom(p);parts=[]
 for root in lid_roots(p):
  parts.append(box(root-1.1,root+12.3,h['y0']-2.3,h['y0']+.2,h['pad0']-2.2,h['pad1']+1.5))
  parts.append(box(root-1.1,root+12.3,h['y0']-h['margin']-.8,h['y0']-1.05,h['pad0']-2.4,h['pad0']-.2))
 right=fuse(parts);return fuse([right,_left_positive_edge(p,right)])

def lid_counterfaces(p):
 h=bg.arm_hatch_geom(p);parts=[]
 for root in lid_roots(p):
  ledge=box(root+9.8,root+12.2,h['y0']-3.6,h['y0']-2.25,h['pad0']-.2,h['pad1'])
  parts += [ledge,_left_positive_edge(p,ledge)]
 return fuse(parts)
