from build_spatial import *
import hashlib
p=ROOT/'Ball_v8_spatial_elbows.FCStd';temp=ROOT/'persistence-test.FCStd'
d=A.openDocument(str(p));m=d.getObject('Motion');k=json.loads((ROOT/'kinematics.json').read_text());r={}
for side in ['r','l']:
 setattr(m,'arm_angle_'+side,23);setattr(m,'elbow_pitch_'+side,40);setattr(m,'elbow_fold_'+side,-25)
d.recompute();expected={n:d.getObject(n).Placement.toMatrix().A for s in k['names'].values() for n in s.values()};d.saveAs(str(temp));A.closeDocument(d.Name)
d=A.openDocument(str(temp));d.recompute();m=d.getObject('Motion')
for n,ex in expected.items():
 o=d.getObject(n);assert max(abs(a-b) for a,b in zip(ex,o.Placement.toMatrix().A))<1e-7,n
 assert o.ExpressionEngine,n
 if 'Proxy' in o.PropertiesList:assert o.Proxy is None,n
 r[n]={'persistent_expression':dict(o.ExpressionEngine)['Placement'],'neutral_shape_placement_identity':neutral(o).Placement.isIdentity(),'proxy_none':getattr(o,'Proxy',None) is None}
assert m.arm_angle_r.Value==23 and m.elbow_pitch_r.Value==40 and m.elbow_fold_r.Value==-25
A.closeDocument(d.Name)
for f in ROOT.glob('persistence-test.*'):f.unlink()
(ROOT/'persistence.json').write_text(json.dumps({'passed':True,'saved_reopened_pose_deg':[23,40,-25],'members':r},indent=2));print('PERSISTENCE PASS',flush=True)
