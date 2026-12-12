"""Spatial orthogonal-axis elbow mechanical prototype. No powered drive claimed.
Input is read only; no dependency on source extraction or previous build scripts.
"""
import os,sys,math,json
from pathlib import Path
sys.path.insert(0,os.environ.get('PYTHONHOME','')+'/lib')
import FreeCAD as A, Part
V=A.Vector
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT.parent/'compact-elbow/Ball_v8_compact_elbows.FCStd'
X=V(1,0,0); U=V(0,24,-42); U.normalize(); S=V(0,-U.z,U.y)
H=V(116,24,-42); J=H+32*U

def fuse(*ss):
 q=ss[0]
 for s in ss[1:]:q=q.fuse(s)
 return q
def rod(r,a,b):return Part.makeCylinder(r,(b-a).Length,a,b-a)
def disk(r,c,axis,a,b):return Part.makeCylinder(r,b-a,c+a*axis,axis)
def ring(c,axis,a,b,r=10):return disk(r,c,axis,a,b).cut(disk(3.2,c,axis,a-1,b+1)).removeSplitter()
def rt(c,axis,angle):return A.Placement(c,A.Rotation(axis,angle))*A.Placement(-c,A.Rotation())
def er(c,axis,angle):
 vec=lambda v:'vector('+ ';'.join(str(x)+' mm' for x in [v.x,v.y,v.z])+')'
 ax='vector('+ ';'.join(str(x) for x in [axis.x,axis.y,axis.z])+')'
 return f'placement({vec(c)}; rotation({ax}; {angle})) * placement({vec(-c)}; rotation(vector(1;0;0); 0 deg))'
def mirror(s):return s.mirror(V(),X)
def neutral(o):
 q=o.Shape.copy();q.Placement=A.Placement();return q

def parts(d):
 # Preserve the fitted collar and radial clamp socket exactly from saved source.
 old=neutral(d.getObject('GArmR'))
 collar=old.common(Part.makeCylinder(33,60,V(90,0,0),X))
 rear=H-16*U
 cross1=rear-13*S;cross2=rear+13*S
 cheeks=[ring(H,S,-14,-10),ring(H,S,10,14)]
 arm=fuse(collar,rod(4,V(100,0,0)+30*U,rear),rod(3,cross1,cross2),rod(3,cross1,H-12.8*S),rod(3,cross2,H+12.8*S),*cheeks).cut(disk(3.2,H,S,-22,22)).cut(disk(4.8,H,S,-20,-14.4))
 # One solid root drum/hub, substantial diagonal web, and open distal fork.
 drum=fuse(ring(H,S,-5,5),ring(H,S,-9.4,9.4,5.8))
 bridge=J+15*S
 link=fuse(drum,rod(4,H+5*U,bridge),rod(3,V(106,bridge.y,bridge.z),V(120,bridge.y,bridge.z)),ring(J,X,-11.5,-8),ring(J,X,2,5.5),rod(3,V(106,J.y+7*S.y,J.z+7*S.z),V(106,bridge.y,bridge.z)),rod(3,V(120,J.y+7*S.y,J.z+7*S.z),V(120,bridge.y,bridge.z)))
 link=link.cut(disk(3.2,H,S,-20,20)).cut(disk(3.2,J,X,-15,10))
 fore=neutral(d.getObject('Compact_fore_R'))
 # Root pin along S; small removable screw retainers are distinct metal solids.
 pin=fuse(disk(4.5,H,S,-16,-14.6),disk(3,H,S,-15,17))
 # M3 tapped end screw, unthreaded nominal CAD envelope; insert from +S.
 pin=pin.cut(disk(1.3,H,S,10,18)).removeSplitter()
 screw=fuse(disk(1.5,H,S,11,18.5),disk(4.5,H,S,17.5,19))
 return {'arm':arm,'link':link,'fore':fore,'pin1':pin,'retainer1':screw,'pin2':neutral(d.getObject('Compact_pin2_R')),'clip2':neutral(d.getObject('Compact_clip2_R')),'clamp':neutral(d.getObject('Compact_clamp_R'))}

def build():
 d=A.openDocument(str(SOURCE));m=d.getObject('Motion')
 for side in ['r','l']:
  for p in ['arm_angle','elbow_pitch','elbow_fold']:setattr(m,p+'_'+side,0)
  for p in ['root_drive','fold_drive']:
   if p+'_'+side in m.PropertiesList:m.setExpression(p+'_'+side,None);m.removeProperty(p+'_'+side)
 d.recompute();p=parts(d)
 names={};geo={}
 for key,q in p.items():
  geo[key]={'valid':q.isValid(),'solids':len(q.Solids),'volume_mm3':q.Volume}
  assert q.isValid() and len(q.Solids)==1,(key,geo[key])
 # Planar transmission is deliberately removed: these are NOT connected motor drives.
 for side in ['R','L']:
  for k in ['pitch','incoming','outgoing','idler','clip1']:
   if d.getObject('Compact_'+k+'_'+side):d.removeObject('Compact_'+k+'_'+side)
  names[side]={}
  h=H if side=='R' else V(-H.x,H.y,H.z);j=J if side=='R' else V(-J.x,J.y,J.z);axis=S if side=='R' else -S
  base=er(V(),X,'Motion.arm_angle_'+side.lower())
  root=base+' * '+er(h,axis,'Motion.elbow_pitch_'+side.lower())
  distal=root+' * '+er(j,X,'Motion.elbow_fold_'+side.lower())
  for key,q in p.items():
   name={'arm':'GArm'+side,'link':'GArmLink'+side}.get(key,'Compact_'+key+'_'+side)
   o=d.getObject(name) or d.addObject('Part::Feature',name)
   if 'Proxy' in o.PropertiesList:o.Proxy=None
   o.setExpression('Placement',None);o.Placement=A.Placement();o.Shape=q if side=='R' else mirror(q)
   o.Label=f'{side} spatial {key}'
   o.setExpression('Placement',distal if key=='fore' else root if key in ['link','pin2','clip2'] else base)
   names[side][key]=name
  tip=V(115.65,J.y,J.z)+90*U
  if side=='L':tip.x=-tip.x
  if 'TipPoint'+side not in m.PropertiesList:m.addProperty('App::PropertyVector','TipPoint'+side,'Spatial kinematics')
  setattr(m,'TipPoint'+side,tip)
  for prop,val in [('Joint1Pivot',h),('Joint1Axis',axis),('Joint2Pivot',j),('Joint2Axis',X)]:
   prop+=side
   if prop not in m.PropertiesList:m.addProperty('App::PropertyVector',prop,'Spatial kinematics')
   setattr(m,prop,val)
  for prop,keys in [('ElbowParts',['link','pin2','clip2']),('ForearmParts',['fore'])]:
   prop+=side
   if prop not in m.PropertiesList:m.addProperty('App::PropertyStringList',prop,'Spatial kinematics')
   setattr(m,prop,[names[side][k] for k in keys])
 for prop,val,typ in [('ElbowKinematics','spatial-v1','String'),('DriveStatus','UNPOWERED: transverse root and distal Bowden/right-angle transmission not engineered','String'),('ElbowMin',0.,'Float'),('ElbowMax',50.,'Float'),('ForearmMin',-35.,'Float'),('ForearmMax',35.,'Float')]:
  if prop not in m.PropertiesList:m.addProperty('App::Property'+typ,prop,'Spatial kinematics')
  setattr(m,prop,val)
 d.recompute();d.saveAs(str(ROOT/'Ball_v8_spatial_elbows.FCStd'))
 k={'version':'spatial-v1','units':'mm, degrees','names':names,'Joint1PivotR':list(H),'Joint1PivotL':[-H.x,H.y,H.z],'Joint1AxisR':list(S),'Joint1AxisL':list(-S),'Joint2PivotR':list(J),'Joint2PivotL':[-J.x,J.y,J.z],'Joint2AxisR':list(X),'Joint2AxisL':list(X),'ElbowPartsR':list(m.ElbowPartsR),'ElbowPartsL':list(m.ElbowPartsL),'ForearmPartsR':list(m.ForearmPartsR),'ForearmPartsL':list(m.ForearmPartsL),'limits_deg':{'elbow':[0,50],'forearm':[-35,35]},'neutral_local_placements':'identity for all replaced/listed shapes','composition':'shoulder X * rotateAround(Joint1Pivot,Joint1Axis,elbow); forearm adds rotateAround(Joint2Pivot,Joint2Axis,fold)','cable_handling':'none: invalid planar cords removed; retained output drums unconnected; no flexible dynamic geometry','TipPointR':list(m.TipPointR),'TipPointL':list(m.TipPointL),'drive_validated':False,'geometry':geo}
 (ROOT/'kinematics.json').write_text(json.dumps(k,indent=2));print('BUILT',geo,flush=True)
if __name__=='__main__':build()
