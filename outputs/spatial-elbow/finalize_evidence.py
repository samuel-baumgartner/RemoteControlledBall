from build_spatial import *
import hashlib,zipfile
p=ROOT/'Ball_v8_spatial_elbows.FCStd';d=A.openDocument(str(p));m=d.getObject('Motion');k=json.loads((ROOT/'kinematics.json').read_text());r=json.loads((ROOT/'validation.json').read_text())
assert 'discrete_geometry_passed' in r,'Grid incomplete'
assert r['discrete_geometry_passed'],'Collisions remain'
assert json.loads((ROOT/'persistence.json').read_text())['passed']
assert json.loads((ROOT/'slider-check/verification.json').read_text())['passed']
for side in ['r','l']:
 assert all(getattr(m,a+'_'+side).Value==0 for a in ['arm_angle','elbow_pitch','elbow_fold'])
loaded={}
for side in ['R','L']:
 for key,n in k['names'][side].items():
  o=d.getObject(n);q=o.Shape;assert q.isValid() and len(q.Solids)==1,n
  if 'Proxy' in o.PropertiesList:assert o.Proxy is None,n
  loaded[n]={'valid':True,'solids':1,'volume_mm3':q.Volume}
for n in ['ShellRightJ','ShellLeftJ']:assert d.getObject(n).ViewObject.Transparency==80 if A.GuiUp else True
r['grid']={'elbow_degrees':list(range(0,51,5)),'forearm_degrees':list(range(-35,36,5)),'poses_per_side':165,'pair_instances_both_sides':130020,'unique_pairs_both_sides':21212,'kernel_candidates_both_sides':1932,'shoulder_degrees':0}
r['loaded_final_geometry']=loaded;r['model_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();r['source_sha256']=hashlib.sha256(SOURCE.read_bytes()).hexdigest();r['saved_neutral']=True
r['persistence_passed']=True;r['parent_slider_verifier_passed']=True
(ROOT/'validation.json').write_text(json.dumps(r,indent=2))
k['limits_geometry_verified']=True;k['powered_acceptance_passed']=False;(ROOT/'kinematics.json').write_text(json.dumps(k,indent=2))
A.closeDocument(d.Name)
print('FINAL GEOMETRY PASS; POWERED ACCEPTANCE FAILED',r['model_sha256'],flush=True)
