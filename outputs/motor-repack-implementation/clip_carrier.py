"""Printable motor carrier prototype. Local U=shaft,V=lateral,W=loading.
A carrier is NOT installed or accepted until frame-root, transmission and world service checks pass.
"""
import FreeCAD as A, Part
V=A.Vector
def box(x0,x1,y0,y1,z0,z1):return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def build(length=39.5,width=42.3,shaft_end=43.25,boss_radius=11,connector=None):
 h=length/2;w=width/2;c=.3;wall=2.4;bottom=-w-c-wall
 # Floor/back/side faces react torque and 5 translation directions.
 rigid=box(-h-c-wall,h+c+wall,-w-c-wall,w+c+wall,bottom,w+c)
 rigid=rigid.cut(box(-h-c,h+c,-w-c,w+c,-w-c,100))
 # Real body/boss/full-shaft path, continuously open toward W+.
 channel=box(h-.01,shaft_end+.5,-boss_radius-c,boss_radius+c,-boss_radius-c,100)
 rigid=rigid.cut(channel)
 if connector:
  x0,x1,y0,y1,z0,z1=connector
  rigid=rigid.cut(box(x0-c,x1+c,y0-c,y1+c,z0-c,100))
 tongues=[]
 for sign in [-1,1]:
  y0,y1=(13,19) if sign>0 else (-19,-13)
  # Entire leaf root remains bonded into the floor and front wall below -w+1.
  rigid=rigid.cut(box(h+c-.01,h+c+wall+.1,y0-.6,y1+.6,-w+1,w+3))
  leaf=box(h+c,h+c+1.2,y0,y1,bottom+1,w+c+1.2)
  # Hook reacts positive W. Bevel on insertion face.
  pts=[V(h-1,y0,w+c),V(h+c,y0,w+c),V(h+c,y0,w+c+2.2),V(h-1,y0,w+c+.7)]
  hook=Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(0,y1-y0,0))
  tongues.append(leaf.fuse(hook).removeSplitter())
 out=rigid.multiFuse(tongues).removeSplitter()
 assert out.isValid() and len(out.Solids)==1,('carrier topology',len(out.Solids))
 return out,tongues,{'clearance_mm':c,'hook_overlap_mm':1,'release_tip_travel_mm':2,'leaf_thickness_mm':1.2,'leaf_width_mm':6,'active_length_mm':2*w+.3,'root_z_mm':-w+1,'bottom_z_mm':bottom,'opening':'+W','status':'prototype requires complete assembly validation'}
