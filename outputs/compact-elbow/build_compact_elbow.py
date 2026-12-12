"""Compact planar elbow; all dimensions mm. Run with bundled FreeCAD Python.
Full 2x2 cord swept envelopes intentionally bound 2mm round cord conservatively.
"""
import os,sys,math,json
from pathlib import Path
sys.path.insert(0,os.environ.get('PYTHONHOME','')+'/lib')
import FreeCAD as A, Part
V=A.Vector
ROOT=Path(__file__).resolve().parent
H1=V(0,24,-42); U=V(0,24,-42); U.normalize(); S=V(0,-U.z,U.y); H2=H1+32*U

def cyl(r,a,b,c=V()): return Part.makeCylinder(r,b-a,V(a,c.y,c.z),V(1,0,0))
def rod(r,a,b): return Part.makeCylinder(r,(b-a).Length,a,b-a)
def fuse(*ss):
 q=ss[0]
 for s in ss[1:]: q=q.fuse(s)
 return q.removeSplitter()
def bore(q,a,b,c): return q.cut(cyl(3.2,a-1,b+1,c)).removeSplitter()
def cheek(a,b,c): return bore(cyl(11,a,b,c),a,b,c)
def bar(a,b,p,q,r):
 # flat capsule in axial plane
 n=V(0,-(q-p).z,(q-p).y); n.normalize(); n*=r
 pts=[V(a,p.y,p.z)+n,V(a,q.y,q.z)+n,V(a,q.y,q.z)-n,V(a,p.y,p.z)-n]
 return fuse(cyl(r,a,b,p),cyl(r,a,b,q),Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(V(b-a,0,0)))
def pulley(a,b,c):
 return fuse(cyl(8,a,b,c),cyl(10,a,a+.4,c),cyl(10,b-.4,b,c))
def loop(x,p,q): return bar(x-1,x+1,p,q,10).cut(bar(x-1.2,x+1.2,p,q,8)).removeSplitter()
def pin(a,b,c):
 q=fuse(cyl(4.5,a,a+1.3,c),cyl(3,a+.8,b,c))
 hole=Part.makeCylinder(.8,12,V(b-1.2,c.y-6,c.z),V(0,1,0))
 return q.cut(hole)
def clip(b,c):
 # Formed-wire keeper: eye head, shank through cross drill, bent tail.
 x=b-1.2
 eye=Part.makeTorus(1.2,.6,V(x,c.y-6.5,c.z),V(1,0,0))
 shank=rod(.6,V(x,c.y-5.4,c.z),V(x,c.y+5,c.z))
 tail=rod(.6,V(x,c.y+4.7,c.z),V(x+2.5,c.y+6.2,c.z))
 return fuse(eye,shank,tail)
def parts():
 # Fixed opposite bridge, with spokes touching both fork cheeks.
 p=H1-14*S
 arm=fuse(bar(98.5,102.5,V(),H1,5),cyl(6,98,102.5),cheek(98.5,102.5,H1),cheek(123.6,126.6,H1),cyl(2.5,98.5,126.6,p),bar(98.5,102.5,H1,p,3),bar(123.6,126.6,H1,p,3))
 arm=fuse(arm,cyl(11,98,102.5)).cut(cyl(7.65,97,104)).cut(cyl(3.2,97,128,H1))
 arm=arm.cut(Part.makeCylinder(1.5,8,V(100.5,-15,0),V(0,1,0)))
 # Clearance pocket around retained shoulder's local raised key (measured input BREP).
 arm=arm.cut(Part.makeBox(2.3,1.5,1.5,V(100.5,7.1,1.3))).removeSplitter()
 # Structural rail lies OUTSIDE pitch loop axial plane; no spoke crosses cord.
 link=fuse(pulley(115,119,H1),cyl(5.8,118.5,122.6,H1),bar(119.8,122.6,H1,H1+14*S,2.5),bar(119.8,122.6,H1+14*S,H2+14*S,2.5),cyl(2.5,104.5,122.6,H2+14*S),cheek(104.5,108,H2),cheek(118,121.5,H2),bar(104.5,108,H2,H2+14*S,3),bar(118,121.5,H2,H2+14*S,3))
 link=link.cut(cyl(3.2,113,124,H1)).cut(cyl(3.2,103,123,H2)).removeSplitter()
 fore=fuse(pulley(109,113,H2),cyl(5.8,112.5,117.3,H2),bar(114,117.3,H2,H2+18*U,4),rod(4,V(115.65,H2.y,H2.z)+16*U,V(115.65,H2.y,H2.z)+90*U))
 fore=fore.cut(cyl(3.2,108,118,H2)).removeSplitter()
 idler=bore(fuse(pulley(104,108,H1),pulley(109,113,H1),cyl(5.5,107,110,H1)),103,114,H1)
 clamp=fuse(Part.makeCylinder(1.5,6.55,V(100.5,-14,0),V(0,1,0)),Part.makeCylinder(2.5,1.5,V(100.5,-14,0),V(0,1,0)))
 return dict(clamp=clamp,arm=arm,link=link,fore=fore,idler=idler,pitch=loop(117,V(),H1),incoming=loop(106,V(),H1),outgoing=loop(111,H1,H2),pin1=pin(97,129,H1),pin2=pin(103,124,H2),clip1=clip(129,H1),clip2=clip(124,H2))
def rot(c,ang): return A.Placement(c,A.Rotation(V(1,0,0),ang)).multiply(A.Placement(-c,A.Rotation()))
def exprrot(c,ang): return f'placement(vector(0 mm; {c.y} mm; {c.z} mm); rotation(vector(1;0;0); {ang})) * placement(vector(0 mm; {-c.y} mm; {-c.z} mm); rotation(vector(1;0;0); 0 deg))'
def expressions(side):
 base=exprrot(V(),f'Motion.arm_angle_{side.lower()}')
 pitch=base+' * '+exprrot(H1,f'Motion.elbow_pitch_{side.lower()}')
 fold=pitch+' * '+exprrot(H2,f'Motion.elbow_fold_{side.lower()}')
 return dict(clamp=base,arm=base,link=pitch,fore=fold,idler=base+' * '+exprrot(H1,f'Motion.elbow_pitch_{side.lower()} + Motion.elbow_fold_{side.lower()}'),pitch=base,incoming=base,outgoing=pitch,pin1=base,pin2=pitch,clip1=base,clip2=pitch)
def world(o):
 s=o.Shape.copy(); s.Placement=o.getGlobalPlacement(); return s

def build():
 d=A.openDocument(str(ROOT/'input/Ball_v8_practical_elbows.FCStd'))
 # Freeze the source's manually overridden BatteryCase Boolean as its saved final solid.
 o=d.getObject('BatteryCase'); shape=o.Shape.copy(); ex=list(o.ExpressionEngine); label=o.Label
 refs=[]
 for owner in o.InList:
  for prop in owner.PropertiesList:
   if owner.getTypeIdOfProperty(prop)=='App::PropertyLinkList' and o in getattr(owner,prop):refs.append((owner,prop,[x.Name for x in getattr(owner,prop)]))
 d.removeObject('BatteryCase');o=d.addObject('Part::Feature','BatteryCase');o.Shape=shape;o.Label=label
 for prop,e in ex:o.setExpression(prop,e)
 for owner,prop,vals in refs:setattr(owner,prop,[d.getObject(n) for n in vals])
 old={k:d.getObject(k).Shape.Volume for k in ['GArmR','GArmLinkR']}
 p=parts()
 for k,s in p.items():
  assert not s.isNull() and s.isValid() and len(s.Solids)==1,(k,len(s.Solids))
 m=d.getObject('Motion')
 for side in ['r','l']:
  for k in ['pitch','fold']: m.addProperty('App::PropertyAngle',f'elbow_{k}_{side}','Compact elbows'); setattr(m,f'elbow_{k}_{side}',0)
 for side in ['r','l']:
  for motor in ['root_drive','fold_drive']:
   m.addProperty('App::PropertyAngle',motor+'_'+side,'Drive commands')
  m.setExpression('root_drive_'+side,'arm_angle_'+side+' + elbow_pitch_'+side)
  m.setExpression('fold_drive_'+side,'arm_angle_'+side+' + elbow_pitch_'+side+' + elbow_fold_'+side)
 names={}
 for side in ['R','L']:
  names[side]={}
  for k,s in p.items():
   name=({'arm':'GArm','link':'GArmLink'}.get(k,'Compact_'+k+'_'))+side
   o=d.getObject(name) or d.addObject('Part::Feature',name)
   if 'Proxy' in o.PropertiesList:o.Proxy=None
   o.setExpression('Placement',None); o.Placement=A.Placement()
   o.Shape=s if side=='R' else s.mirror(V(),V(1,0,0))
   o.setExpression('Placement',expressions(side)[k]); o.Label=f'{side} compact {k}'
   names[side][k]=name
  # Trim only outboard old output pulleys; keep all 11 internal drive solids.
  o=d.getObject('GElbow'+side); s=world(o)
  sign=1 if side=='R' else -1
  tool=Part.makeBox(100,160,160,V(103 if sign==1 else -203,-80,-80))
  kept=s.cut(tool)
  # Identify coaxial shaft and sleeve by overlap near their existing ends.
  ss=list(kept.Solids)
  core=cyl(1.8,100,103) if sign==1 else cyl(1.8,-103,-100)
  shaft=max(ss,key=lambda z:z.common(core).Volume); ss.remove(shaft)
  ring=cyl(4,100,103).cut(cyl(2.7,99,104)) if sign==1 else cyl(4,-103,-100).cut(cyl(2.7,-104,-99))
  sleeve=max(ss,key=lambda z:z.common(ring).Volume); ss.remove(sleeve)
  a=fuse(cyl(1.9,101,119),pulley(115,119,V()))
  b=fuse(cyl(3.6,101,108).cut(cyl(2.7,100,110)),pulley(104,108,V()).cut(cyl(2.7,103,109)))
  if sign<0:a=a.mirror(V(),V(1,0,0));b=b.mirror(V(),V(1,0,0))
  shaft=fuse(shaft,a); sleeve=fuse(sleeve,b)
  assert len(shaft.Solids)==1 and len(sleeve.Solids)==1
  o.Shape=Part.makeCompound(ss+[shaft,sleeve]);o.Placement=A.Placement()
 d.recompute()
 d.saveAs(str(ROOT/'Ball_v8_compact_elbows.FCStd'))
 metrics={'old_axial_span_mm':58.4,'new_axial_span_mm':32,'old_link_mm':46,'new_link_mm':32,'old_arm_and_link_compound_volume_mm3':sum(old.values()),'new_structural_plastic_mm3':sum(p[k].Volume for k in ['arm','link','fore','idler','pin1','pin2']),'new_physical_parts_per_side':12,'old_physical_parts_per_side': 'not reliably recoverable from fused source; old display compound has 9 solids plus upper arm. No fewer-parts claim.','names':names}
 (ROOT/'metrics.json').write_text(json.dumps(metrics,indent=2))
 print('BUILT',metrics,flush=True)
 return d,p
if __name__=='__main__': build()
