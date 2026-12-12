from build import *
d=A.openDocument(str(ROOT/'Ball_v8_spatial_elbows_compact.FCStd'));m=d.Motion;k=json.loads((ROOT/'kinematics.json').read_text());r={}
m.chassis_angle=23
for lo in ['r','l']:m.setExpression('elbow_pitch_'+lo,None);setattr(m,'arm_angle_'+lo,60);setattr(m,'elbow_pitch_'+lo,25);setattr(m,'elbow_fold_'+lo,-20)
d.recompute();expected={}
for side in ['R','L']:
 for fr,ns in k['groups'][side].items():
  for n in ns:
   o=d.getObject(n);assert o.getParentGeoFeatureGroup()==d.Pendulum,n
   e=next(ex for p,ex in o.ExpressionEngine if p=='Placement');p=d.Pendulum.getGlobalPlacement()*o.evalExpression(e)
   assert max(abs(a-b) for a,b in zip(p.toMatrix().A,o.getGlobalPlacement().toMatrix().A))<1e-7,n
   expected[n]=list(p.toMatrix().A)
 for sg in [-1,1]:
  p=H+sg*26*S
  if side=='L':p.x=-p.x
  B=rt(V(),X,60);P=B*rt(getattr(m,'Joint1Pivot'+side),getattr(m,'Joint1Axis'+side),25)
  assert (P.multVec(p)-B.multVec(p)).Length<1e-8
for n in ['GElbowR','GElbowL','GCncShield1','GCncShield2']:
 o=d.getObject(n);assert o.getParentGeoFeatureGroup()==d.Pendulum,n
 assert not any(any(token in expr for token in ['arm_angle','elbow_pitch','elbow_fold'])for prop,expr in o.ExpressionEngine),n
 p=d.Pendulum.getGlobalPlacement()*o.Placement
 assert max(abs(a-b)for a,b in zip(p.toMatrix().A,o.getGlobalPlacement().toMatrix().A))<1e-8,n
 expected[n]=list(p.toMatrix().A)
r['stators_and_shields_common_chassis_only']=True
r['nonzero_global_placements']=expected;r['chassis']=23;r['shoulder']=60;r['root']=25;r['fold']=-20
path=ROOT/'nonzero-reopen.FCStd';d.saveAs(str(path));A.closeDocument(d.Name);d=A.openDocument(str(path))
for n,p in expected.items():assert max(abs(a-b)for a,b in zip(p,d.getObject(n).getGlobalPlacement().toMatrix().A))<1e-7,n
r['passed']=True;(ROOT/'persistence.json').write_text(json.dumps(r,indent=2));A.closeDocument(d.Name);path.unlink()
